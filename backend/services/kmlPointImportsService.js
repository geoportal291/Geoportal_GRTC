const crypto = require('crypto');
const db = require('../conexion');
const { DOMParser } = require('xmldom');
const { kml } = require('@tmcw/togeojson');
const utm = require('utm');
const meters = code => { const match=String(code).match(/(\d+)\+(\d+(?:\.\d+)?)/); return match ? Number(match[1])*1000+Number(match[2]) : /^\d+$/.test(String(code)) ? Number(code) : null; };
const fail = (message, statusCode = 400) => Object.assign(new Error(message), { statusCode });
const quote = value => '"' + String(value).replace(/"/g, '""') + '"';
const canManage = user => user?.rol_nombre === 'ADMIN' || user?.permissions?.proyectos === 'edicion';
const canonical = value => value instanceof Date ? value.toISOString() : Array.isArray(value) ? value.map(canonical) : value && typeof value === 'object' ? Object.fromEntries(Object.keys(value).sort().map(key => [key, canonical(value[key])])) : value;
const fingerprint = value => crypto.createHash('sha256').update(JSON.stringify(canonical(value))).digest('hex');
const secret = () => { if (!process.env.ACCESS_TOKEN_SECRET) throw fail('Falta configurar la firma de confirmaciones.', 503); return process.env.ACCESS_TOKEN_SECRET; };
function sign(payload) {
    const data = Buffer.from(JSON.stringify(payload)).toString('base64url');
    return data + '.' + crypto.createHmac('sha256', secret()).update(data).digest('base64url');
}
function verify(token) {
    if (typeof token !== 'string' || token.length > 4096) throw fail('Confirmación inválida.', 409);
    const [data, signature] = token.split('.');
    const expected = crypto.createHmac('sha256', secret()).update(data || '').digest('base64url');
    if (!signature || signature.length !== expected.length || !crypto.timingSafeEqual(Buffer.from(signature), Buffer.from(expected))) throw fail('Confirmación inválida.', 409);
    let payload; try { payload = JSON.parse(Buffer.from(data, 'base64url').toString()); } catch { throw fail('Confirmación inválida.', 409); }
    if (payload.expiresAt < Date.now()) throw fail('La revisión venció. Revisa nuevamente los puntos.', 409);
    return payload;
}
async function access(client, tramoId, user, write = false) {
    if (!Number.isSafeInteger(Number(tramoId)) || Number(tramoId) <= 0) throw fail('Tramo inválido.');
    const result = await client.query(`SELECT p.* FROM progresivas p WHERE p.id=$1 AND p.parent_id IS NULL
      AND ($2::boolean OR EXISTS (SELECT 1 FROM proyecto_usuarios pu WHERE pu.proyecto_id=p.proyecto_id AND pu.usuario_id=$3))`, [tramoId, user?.rol_nombre === 'ADMIN', user?.id]);
    if (!result.rows.length) throw fail('Tramo no disponible para este usuario.', 403);
    if (write && !canManage(user)) throw fail('Se requiere permiso de edición de proyectos.', 403);
    return result.rows[0];
}
async function ready(client) {
    const result = await client.query("SELECT to_regclass('public.kml_point_imports') AS imports, to_regclass('public.kml_point_retirement_backups') AS backups, to_regclass('public.kml_point_import_items') AS items");
    if (!result.rows[0]?.imports || !result.rows[0]?.backups || !result.rows[0]?.items) throw fail('La gestión de archivos requiere aplicar la migración 20261013_kml_point_imports.', 503);
}
async function files(tramoId, user) {
    const parent = await access(db, tramoId, user); await ready(db);
    const result = await db.query(`SELECT i.id, i.kml_id AS "kmlId", i.filename, i.created_at AS "createdAt", count(x.progresiva_id)::int AS "totalPoints"
      FROM kml_point_imports i LEFT JOIN kml_point_import_items x ON x.import_id=i.id
      WHERE i.tramo_id=$1 AND i.retired_at IS NULL GROUP BY i.id ORDER BY i.created_at`, [tramoId]);
    const legacy = await db.query(`SELECT count(*)::int AS count FROM progresivas p WHERE p.parent_id=$1
      AND p.nombre LIKE 'KML:%' AND p.descripcion='Importado desde KML'
      AND NOT EXISTS (SELECT 1 FROM kml_point_import_items x WHERE x.progresiva_id=p.id)`, [tramoId]);
    if (legacy.rows[0].count || parent.kml_puntos_id) {
        const sourceId = parent.kml_puntos_id || parent.kml_trazado_id;
        const source = sourceId ? await db.query('SELECT kml_filename,kml_uploaded_at FROM kml_trazados WHERE id=$1',[sourceId]) : {rows:[]};
        if (legacy.rows[0].count || !result.rows.some(row => Number(row.kmlId)===Number(parent.kml_puntos_id))) result.rows.push({ id:'legacy', filename:source.rows[0]?.kml_filename || 'Importación histórica KML/KMZ (archivo no identificado)',createdAt:source.rows[0]?.kml_uploaded_at,legacy:true,totalPoints:legacy.rows[0].count });
    }
    return { imports: result.rows, canManage: canManage(user) };
}
async function inspect(client, tramoId, importKey, lock = false) {
    if (importKey !== 'legacy' && !/^\d+$/.test(String(importKey))) throw fail('Importación inválida.');
    let filename = 'Importación histórica KML/KMZ (archivo no identificado)';
    let legacyPoints = [], sourceKmlId = null;
    if (importKey === 'legacy') {
        const source = await client.query(`SELECT k.id,k.kml_filename,k.datos_kml,(p.kml_puntos_id IS NULL) AS "fallbackTrack" FROM progresivas p JOIN kml_trazados k ON k.id=COALESCE(p.kml_puntos_id,p.kml_trazado_id) WHERE p.id=$1`, [tramoId]);
        const file = source.rows[0];
        if (file?.datos_kml && Buffer.byteLength(file.datos_kml,'utf8') <= 8*1024*1024) {
            try {
                const geo = kml(new DOMParser().parseFromString(file.datos_kml,'text/xml'));
                if (file.fallbackTrack && geo.features.some(f => f.geometry?.type!=='Point')) throw fail('El trazado vial no se puede retirar como archivo de puntos.');
                legacyPoints = geo.features.filter(f => f.geometry?.type==='Point' && meters(f.properties?.name)!==null).map(f => ({ meters:meters(f.properties.name), coordinates:f.geometry.coordinates }));
                if (legacyPoints.length) { sourceKmlId=file.id; filename=file.kml_filename; }
            } catch { legacyPoints=[]; }
        }
    }
    if (importKey !== 'legacy') {
        const batch = await client.query('SELECT * FROM kml_point_imports WHERE id=$1 AND tramo_id=$2 AND retired_at IS NULL', [importKey, tramoId]);
        if (!batch.rows.length) throw fail('Importación no encontrada.', 404);
        filename = batch.rows[0].filename;
    }
    const rows = await client.query(`SELECT p.* FROM progresivas p WHERE p.parent_id=$1 AND
      (($2='legacy' AND p.nombre LIKE 'KML:%' AND p.descripcion='Importado desde KML'
        AND NOT EXISTS (SELECT 1 FROM kml_point_import_items x WHERE x.progresiva_id=p.id))
       OR ($2<>'legacy' AND EXISTS (SELECT 1 FROM kml_point_import_items x WHERE x.import_id::text=$2 AND x.progresiva_id=p.id AND x.created)))
      ORDER BY p.id ${lock ? 'FOR UPDATE OF p' : ''}`, [tramoId, String(importKey)]);
    // Revisar todas las FK entrantes, incluidas tablas que no conocemos todavía. No confiar en cascadas.
    const references = await client.query(`SELECT ns.nspname AS schema, cl.relname AS table, at.attname AS column, array_length(co.conkey,1)>1 AS composite
      FROM pg_constraint co JOIN pg_class cl ON cl.oid=co.conrelid JOIN pg_namespace ns ON ns.oid=cl.relnamespace
      JOIN pg_attribute at ON at.attrelid=co.conrelid AND at.attnum=co.conkey[1]
      WHERE co.contype='f' AND co.confrelid='public.progresivas'::regclass`);
    if (lock) {
        const tables = new Set(references.rows.map(r => `${quote(r.schema)}.${quote(r.table)}`));
        tables.add('public.estratos'); tables.add('public.progresiva_imagenes');
        for (const table of [...tables].sort()) await client.query(`LOCK TABLE ${table} IN SHARE ROW EXCLUSIVE MODE`);
    }
    const ids = rows.rows.map(p => p.id), reasons = new Map(ids.map(id => [id, []]));
    if (ids.length) {
        for (const ref of references.rows) {
            if (ref.composite) { ids.forEach(id=>reasons.get(id).push(`Referencia compuesta sin verificación: ${ref.table}`)); continue; }
            const found = await client.query(`SELECT DISTINCT ${quote(ref.column)} AS id FROM ${quote(ref.schema)}.${quote(ref.table)} WHERE ${quote(ref.column)}=ANY($1::int[])`, [ids]);
            found.rows.forEach(p => reasons.get(p.id)?.push(`Referencia: ${ref.table}`));
        }
        const strata = await client.query("SELECT DISTINCT parent_id AS id FROM estratos WHERE parent_type='progresiva' AND parent_id=ANY($1::int[])", [ids]);
        strata.rows.forEach(p => reasons.get(p.id)?.push('Estratos / ensayos'));
    }
    const candidates = [], protectedRows = [];
    for (const p of rows.rows) {
        const why = reasons.get(p.id);
        if (importKey === 'legacy') {
            const value = meters(String(p.codigo).replace(new RegExp('^'+Number(tramoId)+'-'),''));
            const zone = parseInt(p.linea,10);
            const matches = legacyPoints.filter(point => point.meters===value);
            let spatialMatch = false;
            if ([17,18,19].includes(zone)) for (const point of matches) {
                try { const coordinate=utm.fromLatLon(point.coordinates[1],point.coordinates[0],zone);
                    if (Math.hypot(coordinate.easting-Number(p.coordenada_este),coordinate.northing-Number(p.coordenada_norte))<=2) spatialMatch=true;
                } catch { /* Coordenada inválida: no se considera una coincidencia. */ }
            }
            if (!spatialMatch) why.push('Origen histórico no verificado en el archivo actual');
        }
        if (!['C', 'CENTRO'].includes(String(p.lado || '').toUpperCase()) || p.estado !== 'pendiente' || p.estrato_id || p.tipo_via || p.tipo_ensayo || p.fecha_ejecucion || p.es_principal || p.kml_trazado_id || p.kml_puntos_id) why.push('Datos de campo o estado modificado');
        if (importKey !== 'legacy') {
            const item = await client.query('SELECT snapshot FROM kml_point_import_items WHERE import_id=$1 AND progresiva_id=$2', [importKey, p.id]);
            if (fingerprint(item.rows[0]?.snapshot) !== fingerprint(p)) why.push('Progresiva modificada después de importar');
        }
        (why.length ? protectedRows : candidates).push(why.length ? { ...p, reasons: [...new Set(why)] } : p);
    }
    return { filename, sourceKmlId, candidates, protected: protectedRows, legacy: importKey === 'legacy' };
}
async function preview(tramoId, importKey, user) {
    await access(db, tramoId, user, true); await ready(db);
    const result = await inspect(db, tramoId, importKey);
    const expiresAt = Date.now() + 10 * 60 * 1000;
    const token = sign({ tramoId: String(tramoId), importKey: String(importKey), userId: user.id, expiresAt, hash: fingerprint(result) });
    return { ...result, candidateCount: result.candidates.length, protectedCount: result.protected.length, token, expiresAt };
}
async function retire(tramoId, importKey, body, user) {
    if (body.confirmed !== true) throw fail('Se requiere confirmar la retirada.');
    const confirmation = verify(body.token);
    if (confirmation.tramoId !== String(tramoId) || confirmation.importKey !== String(importKey) || confirmation.userId !== user.id) throw fail('La confirmación pertenece a otra revisión.', 409);
    const client = await db.connect();
    try {
        await client.query('BEGIN'); await access(client, tramoId, user, true); await ready(client);
        await client.query('SELECT id FROM progresivas WHERE id=$1 FOR UPDATE', [tramoId]);
        const result = await inspect(client, tramoId, importKey, true);
        if (confirmation.hash !== fingerprint(result) || Number(body.expectedCount) !== result.candidates.length) throw fail('Los puntos cambiaron. Revisa nuevamente antes de retirar.', 409);
        if (!result.candidates.length) throw fail('No hay puntos sin datos que se puedan retirar.');
        const parent = await client.query('SELECT * FROM progresivas WHERE id=$1',[tramoId]);
        const source = importKey==='legacy' ? result.sourceKmlId : (await client.query('SELECT kml_id FROM kml_point_imports WHERE id=$1',[importKey])).rows[0]?.kml_id;
        const backup = await client.query('INSERT INTO kml_point_retirement_backups (tramo_id,import_key,created_by,payload) VALUES ($1,$2,$3,$4::jsonb) RETURNING id', [tramoId, String(importKey), user.id, JSON.stringify({...result,parent:parent.rows[0],sourceKmlId:source})]);
        // El respaldo se inserta primero. Las filas con referencias/datos nunca entran en esta lista.
        const removed = await client.query('DELETE FROM progresivas WHERE parent_id=$1 AND id=ANY($2::int[]) RETURNING id', [tramoId, result.candidates.map(p => p.id)]);
        if (removed.rowCount !== result.candidates.length) throw fail('La retirada cambió; operación revertida.', 409);
        if (importKey !== 'legacy') await client.query('UPDATE kml_point_imports SET retired_at=now() WHERE id=$1', [importKey]);
        // Mantener el archivo físico y el trazado; ocultar únicamente la capa de puntos de este archivo.
        if (source) await client.query(`UPDATE progresivas SET kml_puntos_id=NULL,actualizado_en=now() WHERE id=$1 AND kml_puntos_id=$2
          AND NOT EXISTS (SELECT 1 FROM kml_point_imports i WHERE i.tramo_id=$1 AND i.kml_id=$2 AND i.retired_at IS NULL)`,[tramoId,source]);
        if (importKey==='legacy' && source && !parent.rows[0].kml_puntos_id) await client.query('UPDATE progresivas SET kml_trazado_id=NULL,actualizado_en=now() WHERE id=$1 AND kml_trazado_id=$2',[tramoId,source]);
        await client.query('COMMIT');
        return { retiredCount: removed.rowCount, protectedCount: result.protected.length, backupId: backup.rows[0].id };
    } catch (error) { await client.query('ROLLBACK'); throw error; } finally { client.release(); }
}
async function importPoints(tramoId, body, user) {
    if (!Array.isArray(body.points) || !body.points.length || body.points.length > 10000) throw fail('Se requieren entre 1 y 10000 puntos.');
    if (!Number.isSafeInteger(Number(body.kmlId)) || Number(body.kmlId) <= 0) throw fail('Archivo KML/KMZ inválido.');
    const points = body.points.map(point => {
        const code = String(point.codigo || '').trim().replace(new RegExp('^' + Number(tramoId) + '-'), '');
        if (!/^\d{1,5}(?:\+\d{1,3}(?:\.\d+)?)?$/.test(code)) throw fail('Código de progresiva inválido.');
        const east = Number(point.coordenada_este), north = Number(point.coordenada_norte), zone = Number(point.zona_utm);
        if (!Number.isFinite(east) || !Number.isFinite(north) || east < 100000 || east > 1000000 || north < 0 || north > 10000000 || ![17,18,19].includes(zone)) throw fail('Coordenadas UTM inválidas.');
        const parts = code.split('+'); const meters = parts.length === 2 ? Number(parts[0])*1000+Number(parts[1]) : Number(code);
        return { code, east, north, zone: String(zone), meters, name: String(point.nombre || `KML: ${code}`).slice(0,100) };
    });
    if (new Set(points.map(p => p.meters)).size !== points.length) throw fail('El archivo contiene progresivas repetidas.');
    const client = await db.connect();
    try {
        await client.query('BEGIN'); const parent = await access(client, tramoId, user, true); await ready(client);
        await client.query('SELECT id FROM progresivas WHERE id=$1 FOR UPDATE', [tramoId]);
        if (Number(parent.kml_puntos_id) !== Number(body.kmlId)) throw fail('El archivo no está asociado a los puntos de este tramo.');
        const file = await client.query('SELECT kml_filename FROM kml_trazados WHERE id=$1', [body.kmlId]);
        if (!file.rows.length) throw fail('Archivo no encontrado.',404);
        const batch = await client.query('INSERT INTO kml_point_imports (tramo_id,kml_id,filename,created_by) VALUES ($1,$2,$3,$4) RETURNING id', [tramoId, body.kmlId, file.rows[0].kml_filename, user.id]);
        const children = await client.query('SELECT * FROM progresivas WHERE parent_id=$1 FOR UPDATE', [tramoId]);
        const byMeters = new Map();
        for (const child of children.rows) {
            const code = String(child.codigo).replace(new RegExp('^'+Number(tramoId)+'-'), '');
            const parts = code.split('+'); const meters = parts.length===2 ? Number(parts[0])*1000+Number(parts[1]) : Number(code);
            if (!byMeters.has(meters)) byMeters.set(meters, []); byMeters.get(meters).push(child);
        }
        const toCreate=[],toUpdate=[];
        for (const point of points) {
            const matches = byMeters.get(point.meters) || [];
            if (matches.length > 1) throw fail(`La progresiva ${point.code} es ambigua; revisa los duplicados.`,409);
            if(matches.length)toUpdate.push({...point,id:matches[0].id});else toCreate.push(point);
        }
        for (const [list,created] of [[toCreate,true],[toUpdate,false]]) for(let start=0;start<list.length;start+=250) {
            const chunk=list.slice(start,start+250);
            // Inserciones y actualizaciones en lotes limitados; no tocar ningún perfil técnico.
            const result=created ? await client.query(`INSERT INTO progresivas (proyecto_id,parent_id,codigo,nombre,descripcion,progresiva_inicial,progresiva_final,estado,coordenada_este,coordenada_norte,linea,lado)
              SELECT $1,$2,$2::text||'-'||x.code,x.name,'Importado desde KML',x.meters::text,x.meters::text,'pendiente',x.east,x.north,x.zone,'C'
              FROM jsonb_to_recordset($3::jsonb) AS x(code text,name text,meters numeric,east numeric,north numeric,zone text) RETURNING *`,[parent.proyecto_id,tramoId,JSON.stringify(chunk)])
              : await client.query(`UPDATE progresivas p SET coordenada_este=x.east,coordenada_norte=x.north,linea=x.zone,actualizado_en=now()
                FROM jsonb_to_recordset($2::jsonb) AS x(id integer,east numeric,north numeric,zone text) WHERE p.id=x.id AND p.parent_id=$1 RETURNING p.*`,[tramoId,JSON.stringify(chunk)]);
            if(result.rows.length!==chunk.length)throw fail('La importación cambió; operación revertida.',409);
            await client.query(`INSERT INTO kml_point_import_items (import_id,progresiva_id,created,snapshot)
              SELECT $1,x.id,$2,x.snapshot FROM jsonb_to_recordset($3::jsonb) AS x(id integer,snapshot jsonb)`,[batch.rows[0].id,created,JSON.stringify(result.rows.map(snapshot=>({id:snapshot.id,snapshot})))]);
        }
        const createdCount=toCreate.length,updatedCount=toUpdate.length;
        await client.query('COMMIT'); return { createdCount,updatedCount,importId:batch.rows[0].id };
    } catch(error) { await client.query('ROLLBACK'); throw error; } finally { client.release(); }
}
async function getBackup(tramoId, backupId, user) {
    await access(db,tramoId,user,true); await ready(db);
    const result=await db.query('SELECT * FROM kml_point_retirement_backups WHERE id=$1 AND tramo_id=$2',[backupId,tramoId]);
    if (!result.rows.length) throw fail('Respaldo no encontrado.',404);
    return result.rows[0];
}
module.exports = { files, preview, retire, importPoints, getBackup, access, ready, fingerprint, sign, verify, inspect };
