"""Regresión CBR/índice/calibración/historial y preservación binaria ZIP.

--excel recalcula fixture aislado, sin ejecutar macros, contra original readonly.
"""
import json,sys,tempfile,subprocess,hashlib,math
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
from probar_maestro_worker import payload,RAIZ,PLANTILLA,WORKER
sys.path.insert(0,str(RAIZ/'backend'/'python_worker'))
from excel_maestro import ruta_hojas,NS_MAIN

def main():
    with tempfile.TemporaryDirectory(prefix='grtc-cbr-test-') as temp:
        root=Path(temp); src=payload(root)
        data=[json.loads(l) for l in src.read_text(encoding='utf8').splitlines()]
        cbr=next(l for l in data if l.get('id')==506)
        cbr['datos_ensayo']={'general_fields':{'constante_anillo':12.543,'area_piston_cm2':math.pi*4.96**2/4,
            'altura_disco_esp_pulg':2.42,'carga_patron_01':70.31,'carga_patron_02':105.46},'tables':{}}
        tables=cbr['datos_ensayo']['tables']
        for name in ['datos_molde','compactacion','capsulas','absorcion']: tables[name]={}
        for i in range(1,4):
            key=f'm{i}'
            tables['datos_molde'][key]={'codigo_molde':str(i),'altura_cm':12.0,'diametro_cm':15.2}
            tables['compactacion'][key]={'peso_molde_muestra_compacta':12000+i*100,'peso_molde':7500}
            tables['capsulas'][key]={'codigo_capsula':f'C{i}','peso_capsula':20,'capsula_suelo_humedo':130,'capsula_suelo_seco':120}
            tables['absorcion'][key]={'peso_despues_inmersion':12300+i*100}
        tables['expansion']={f'h{h}':{f'm{i}_mm':0 if h==0 else h/24*0.1 for i in range(1,4)} for h in [0,24,48,72,96]}
        tables['penetracion']={f'p{p}':{f'm{i}_dial':p*10+i for i in range(1,4)} for p in range(1,10)}
        limits=next(l for l in data if l.get('id')==503)
        limits['datos_ensayo']['tables']['humedad_natural']={str(i):{'codigo':f'H{i}','tara':20,'humedo':140,'seco':120} for i in [1,2]}
        proctor=next(l for l in data if l.get('id')==502)
        proctor['datos_ensayo']['general_fields'].update({'diametro_cm':15.2,'altura_cm':12.0})
        # Otro ensayo misma muestra: índice único, no segunda fila por familia.
        same=json.loads(json.dumps(limits)); same['id']=509; same['calicata']=cbr['calicata']; same['estrato']=cbr['estrato'];data.append(same)
        old=json.loads(json.dumps(cbr)); old['id']=499;old['fecha']='2020-01-01'; data.append(old)
        src.write_text('\n'.join(json.dumps(l) for l in data),encoding='utf8')
        out=root/'cbr.xlsm'
        result=subprocess.run([sys.executable,str(WORKER),'--payload',str(src),'--output',str(out),'--plantilla',str(PLANTILLA)],capture_output=True,text=True,check=True)
        report=json.loads(result.stdout); assert report['integrados']==8 and report['omitidos']==2,report
        assert any('hist' in a.lower() for a in report['avisos'])
        # Las variantes reales comparten config_key; nunca tratarlas como estándar.
        variant_data=list(data)
        for i,variante in enumerate(['Anillo','Inalterada','A25'],520):
            item=json.loads(json.dumps(cbr));item['id']=i;item['datos_ensayo']['general_fields']['variante_cbr']=variante;variant_data.append(item)
        for i,metodo in enumerate(['A','B','C'],530):
            item=json.loads(json.dumps(proctor));item['id']=i;item['datos_ensayo']['general_fields']['metodo_proctor']=metodo;variant_data.append(item)
        item=json.loads(json.dumps(cbr));item['id']=540;item['datos_ensayo']={'general_fields.variante_cbr':'Anillo'};variant_data.append(item)
        item=json.loads(json.dumps(proctor));item['id']=541;item['resultado']={'results.metodo_abc':'C'};variant_data.append(item)
        src.write_text('\n'.join(json.dumps(l) for l in variant_data),encoding='utf8')
        result=subprocess.run([sys.executable,str(WORKER),'--payload',str(src),'--output',str(out),'--plantilla',str(PLANTILLA)],capture_output=True,text=True,check=True)
        variant_report=json.loads(result.stdout)
        assert variant_report['integrados']==8 and variant_report['omitidos']==10,variant_report
        # Los cuatro Proctor históricos no verificables comparten ahora una
        # categoría pendiente única; cada ID conserva su aviso independiente.
        assert set(variant_report['tipos_pendientes'])=={
            'CBR Anillo','CBR Inalterada','CBR A25','Proctor ABC'},variant_report
        for id_pendiente in [530,531,532,541]:
            assert any(f'Ensayo {id_pendiente} omitido:' in aviso for aviso in variant_report['avisos']),id_pendiente
        with ZipFile(out) as z,ZipFile(PLANTILLA) as base:
            routes=ruta_hojas(z)
            def cell(sheet,ref): return E.fromstring(z.read(routes[sheet])).find(f'.//{{{NS_MAIN}}}c[@r="{ref}"]')
            assert cell('CBR_BD','F8').find(f'{{{NS_MAIN}}}v').text=='12.0'
            assert cell('CBR_BD','BZ8').find(f'{{{NS_MAIN}}}v').text=='12.543'
            assert cell('HUM_DB','F5').get('t')=='inlineStr'
            assert cell('PR_DE_BD','Q4').find(f'{{{NS_MAIN}}}f') is not None
            assert report['filas_muestras']==6
            for part in base.namelist():
                if part.endswith('vbaProject.bin') or part.startswith('xl/drawings/') or part.startswith('xl/media/'):
                    assert hashlib.sha256(z.read(part)).digest()==hashlib.sha256(base.read(part)).digest(),part
        if '--excel' in sys.argv:
            import win32com.client
            xl=win32com.client.DispatchEx('Excel.Application');xl.Visible=False;xl.DisplayAlerts=False;xl.EnableEvents=False;xl.AutomationSecurity=3
            books=[]
            try:
                actual=xl.Workbooks.Open(str(out),0,True);books.append(actual)
                original=xl.Workbooks.Open(str(RAIZ/'backend/templates/maestro_mtc_original.xlsm'),0,True);books.append(original)
                code='CU10410001023'
                original.Worksheets('CBR_BD').Range('A3').Value=code
                # Compara datos crudos realmente mapeados en misma fila original.
                for col in range(6,78):
                    original.Worksheets('CBR_BD').Cells(3,col).Value=actual.Worksheets('CBR_BD').Cells(8,col).Value
                for book in books: book.Worksheets('Res').Range('C12').Value=code
                xl.CalculateFullRebuild()
                for ref in ['F14','F15','F16','F19','F20','F25','F26','F27','F28','F31','G54','H54','S49','S50']:
                    a=actual.Worksheets('F_CBR').Range(ref).Value;b=original.Worksheets('F_CBR').Range(ref).Value
                    assert a==b or isinstance(a,(float,int)) and isinstance(b,(float,int)) and abs(a-b)<1e-7,(ref,a,b)
                print('PASS Excel nativo CBR 14 celdas equivalentes original; macros deshabilitadas')
            finally:
                for book in books: book.Close(False)
                xl.Quit()
        print('PASS índice único, CBR raw, humedad natural, volumen vivo, historial, variantes omitidas explícitas y hashes VBA/drawings/media')

if __name__=='__main__':main()
