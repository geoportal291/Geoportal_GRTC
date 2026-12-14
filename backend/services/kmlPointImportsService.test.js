const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const crypto = require('node:crypto');
function load(db, features=[]) {
    const module={exports:{}};
    vm.runInNewContext(fs.readFileSync(__dirname+'/kmlPointImportsService.js','utf8'), {
        module, Buffer, Date, console, process:{env:{ACCESS_TOKEN_SECRET:'test-only-confirmation-secret'}},
        require(name) { if(name==='../conexion')return db;
            if(name==='crypto')return crypto;
            if(name==='xmldom')return {DOMParser:class{parseFromString(){return {};}}};
            if(name==='@tmcw/togeojson')return {kml:()=>({features})};
            if(name==='utm')return {fromLatLon:()=>({easting:767000,northing:8604000})};
            throw new Error(name);
        }
    }); return module.exports;
}
const user={id:9,rol_nombre:'ADMIN'};
test('Firma vincula la revisión y rechaza alteraciones y expiración',()=>{
    const service=load({}); const token=service.sign({expiresAt:Date.now()+1000,tramoId:'1'});
    assert.equal(service.verify(token).tramoId,'1');
    assert.throws(()=>service.verify(token+'x'),/inválida/);
    assert.throws(()=>service.verify(service.sign({expiresAt:0})),/venció/);
});
test('Snapshot JSON preserva comparación de fechas y orden de claves',()=>{
    const service=load({});
    assert.equal(service.fingerprint({z:1,a:new Date('2026-01-01')}),service.fingerprint({a:'2026-01-01T00:00:00.000Z',z:1}));
});
test('Retirada requiere consentimiento y no abre transacción sin él',async()=>{
    const service=load({connect(){throw new Error('No debe conectar');}});
    await assert.rejects(service.retire(1,'legacy',{},user),/confirmar/);
});
test('Importación rechaza coordenadas y duplicados antes de escribir',async()=>{
    const service=load({connect(){throw new Error('No debe conectar');}});
    await assert.rejects(service.importPoints(1,{kmlId:1,points:[{codigo:'0100',coordenada_este:NaN}]},user),/UTM/);
    const point={codigo:'0100',coordenada_este:767000,coordenada_norte:8604000,zona_utm:18};
    await assert.rejects(service.importPoints(1,{kmlId:1,points:[point,point]},user),/repetidas/);
});
test('Legado sin archivo verificable queda protegido, aunque sus marcadores parezcan KML',async()=>{
    const point={id:3,codigo:'1-0100',nombre:'KML: 0+100',descripcion:'Importado desde KML',lado:'C',estado:'pendiente',linea:'18'};
    const service=load({async query(sql){
        if(sql.includes('COALESCE(p.kml_puntos_id'))return {rows:[]};
        if(sql.includes('SELECT p.*'))return {rows:[point]};
        return {rows:[]};
    }});
    const result=await service.inspect({query:async sql=>sql.includes('SELECT p.*')?{rows:[point]}:{rows:[]}},1,'legacy');
    assert.equal(result.candidates.length,0);assert.equal(result.protected.length,1);
    assert.ok(result.protected[0].reasons.some(reason=>reason.includes('no verificado')));
});
test('Cambio entre revisión y confirmación revierte transacción sin eliminar',async()=>{
    const queries=[];
    const client={release(){queries.push('release');},async query(sql){queries.push(sql);
        if(sql.includes('SELECT p.* FROM progresivas p WHERE p.id'))return {rows:[{id:1}]};
        if(sql.includes('to_regclass'))return {rows:[{imports:true,backups:true,items:true}]};
        return {rows:[]};
    }};
    const service=load({connect:async()=>client});
    const token=service.sign({tramoId:'1',importKey:'legacy',userId:9,expiresAt:Date.now()+10000,hash:'stale'});
    await assert.rejects(service.retire(1,'legacy',{confirmed:true,expectedCount:2,token},user),/cambiaron/);
    assert.ok(queries.includes('ROLLBACK'));assert.ok(!queries.some(sql=>sql.startsWith('DELETE')));
});
test('Respaldo precede retirada y desvincula sólo puntos; conserva registros técnicos',async()=>{
    const queries=[];
    const point={id:3,codigo:'1-0100',nombre:'KML: 0+100',descripcion:'Importado desde KML',lado:'C',estado:'pendiente'};
    const technical={...point,id:4,codigo:'1-0500',tipo_via:1};
    const client={release(){},async query(sql,params){queries.push({sql,params});
        if(sql.includes('SELECT p.* FROM progresivas p WHERE p.id'))return {rows:[{id:1,kml_puntos_id:8}]};
        if(sql.includes('to_regclass'))return {rows:[{imports:true,backups:true,items:true}]};
        if(sql.startsWith('SELECT * FROM kml_point_imports'))return {rows:[{id:7,filename:'puntos.kmz'}]};
        if(sql.startsWith('SELECT p.*'))return {rows:[point,technical]};
        if(sql.startsWith('SELECT snapshot'))return {rows:[{snapshot:params[1]===3?point:technical}]};
        if(sql.startsWith('SELECT * FROM progresivas'))return {rows:[{id:1,kml_puntos_id:8,kml_trazado_id:9}]};
        if(sql.startsWith('SELECT kml_id'))return {rows:[{kml_id:8}]};
        if(sql.startsWith('INSERT INTO kml_point_retirement_backups'))return {rows:[{id:42}]};
        if(sql.startsWith('DELETE FROM progresivas'))return {rows:[{id:3}],rowCount:1};
        return {rows:[]};
    }};
    const service=load({connect:async()=>client});
    const reviewed=await service.inspect(client,1,'7');
    const token=service.sign({tramoId:'1',importKey:'7',userId:9,expiresAt:Date.now()+10000,hash:service.fingerprint(reviewed)});
    const result=await service.retire(1,'7',{confirmed:true,expectedCount:1,token},user);
    assert.equal(result.retiredCount,1);assert.equal(result.protectedCount,1);assert.equal(result.backupId,42);
    const insert=queries.findIndex(q=>q.sql.startsWith('INSERT INTO kml_point_retirement_backups'));
    const removal=queries.findIndex(q=>q.sql.startsWith('DELETE FROM progresivas'));
    assert.ok(insert>=0 && insert<removal);
    assert.deepEqual(Array.from(queries[removal].params[1]),[3]);
    assert.ok(queries.some(q=>q.sql.includes('SET kml_puntos_id=NULL') && q.params[1]===8));
    assert.ok(!queries.some(q=>q.sql.includes('SET kml_trazado_id=NULL')));
    assert.ok(queries.some(q=>q.sql==='COMMIT'));
});
test('Legado verifica código y geometría, y una FK de fotos impide retirarlo',async()=>{
    const points=[1,2,3].map(id=>({id,codigo:`1-${id}00`,nombre:`KML: 0+${id}00`,descripcion:'Importado desde KML',lado:'C',estado:'pendiente',linea:'18',coordenada_este:id===3?770000:767000,coordenada_norte:8604000}));
    const client={async query(sql){
        if(sql.includes('COALESCE(p.kml_puntos_id'))return {rows:[{id:8,kml_filename:'puntos.kmz',datos_kml:'<kml/>',fallbackTrack:false}]};
        if(sql.startsWith('SELECT p.*'))return {rows:points};
        if(sql.includes('FROM pg_constraint'))return {rows:[{schema:'public',table:'progresiva_imagenes',column:'progresiva_id',composite:false}]};
        if(sql.includes('FROM "public"."progresiva_imagenes"'))return {rows:[{id:2}]};
        return {rows:[]};
    }};
    const features=points.map((point,index)=>({properties:{name:`0+${(index+1)*100}`},geometry:{type:'Point',coordinates:[-72,-12]}}));
    const service=load(client,features); const result=await service.inspect(client,1,'legacy');
    assert.equal(result.filename,'puntos.kmz');assert.equal(result.sourceKmlId,8);
    assert.deepEqual(Array.from(result.candidates.map(p=>p.id)),[1]);
    assert.ok(result.protected.find(p=>p.id===2).reasons.includes('Referencia: progresiva_imagenes'));
    assert.ok(result.protected.find(p=>p.id===3).reasons.some(reason=>reason.includes('no verificado')));
});
test('Importa en lotes250 y actualiza coordenadas sin tocar estratos existentes',async()=>{
    const queries=[];let nextId=1000;
    const client={release(){},async query(sql,params){queries.push({sql,params});
        if(sql.includes('SELECT p.* FROM progresivas p WHERE p.id'))return {rows:[{id:1,proyecto_id:7,kml_puntos_id:8}]};
        if(sql.includes('to_regclass'))return {rows:[{imports:true,backups:true,items:true}]};
        if(sql.startsWith('SELECT kml_filename'))return {rows:[{kml_filename:'puntos.kmz'}]};
        if(sql.startsWith('INSERT INTO kml_point_imports '))return {rows:[{id:7}]};
        if(sql.startsWith('SELECT * FROM progresivas WHERE parent_id'))return {rows:[{id:44,codigo:'1-0100',estrato_id:50}]};
        if(sql.startsWith('INSERT INTO progresivas '))return {rows:JSON.parse(params[2]).map(point=>({id:nextId++,codigo:'1-'+point.code}))};
        if(sql.startsWith('UPDATE progresivas p SET'))return {rows:JSON.parse(params[1]).map(point=>({...point,estrato_id:50}))};
        return {rows:[]};
    }};
    const service=load({connect:async()=>client});
    const points=Array.from({length:502},(_,index)=>({codigo:String(index+100),nombre:'KML: '+(index+100),coordenada_este:767000,coordenada_norte:8604000,zona_utm:18}));
    const result=await service.importPoints(1,{kmlId:8,points},user);
    assert.equal(result.createdCount,501);assert.equal(result.updatedCount,1);
    const inserts=queries.filter(q=>q.sql.startsWith('INSERT INTO progresivas '));
    assert.deepEqual(inserts.map(q=>JSON.parse(q.params[2]).length),[250,250,1]);
    const updates=queries.filter(q=>q.sql.startsWith('UPDATE progresivas p SET'));
    assert.equal(updates.length,1);assert.ok(!updates[0].sql.includes('estrato'));
    assert.ok(!queries.some(q=>q.sql.startsWith('DELETE')));
    assert.ok(queries.some(q=>q.sql==='COMMIT'));
});
