"""Regresión contrato CBR V1, clones nativos y preservación del maestro.

--excel verifica recálculo seguro y fórmulas originales de carga/densidad.
"""
import json,sys,tempfile,subprocess,math,hashlib
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
from probar_maestro_worker import payload,RAIZ,PLANTILLA,WORKER
sys.path.insert(0,str(RAIZ/'backend/python_worker'))
from excel_maestro import ruta_hojas,NS_MAIN,resolver
import cbr_variantes as CV

def datos(tipo):
    gf={'variante_cbr':tipo,'certificado_calibracion':'CERT-FIXTURE-2026',
        'calibracion_tipo':{'Anillo':'linear_lb','A25':'polynomial_lb','Inalterada':'direct_kg'}[tipo],
        'area_piston_cm2':math.pi*4.96**2/4,'carga_patron_01':70.31,'carga_patron_02':105.46,
        'anillo_a':.001,'anillo_b':5,'anillo_c':0,'anillo_escala':1,'mds_referencia':1.9,'och_referencia':10}
    molds={}
    for i in range(1,4):
        molds[f'm{i}']={'codigo_molde':str(i),'diametro_cm':15.2,'altura_util_cm':12,
            'peso_molde':6000,'peso_molde_suelo_antes':11200-i*500,'peso_molde_suelo_despues':11300-i*500,
            'tara_antes':20,'humedo_antes':130,'seco_antes':120,
            'tara_despues':20,'humedo_despues':130,'seco_despues':120,
            'correccion_origen_mm':0,'repeticion_confirmada':'Si','condicion':'SATURADO'}
    return {'general_fields':gf,'tables':{'cbr_variante_moldes':molds,
        'cbr_variante_expansion':{f'h{h}':{f'm{i}_mm':h/96*.4 for i in range(1,4)} for h in [0,24,48,72,96]},
        'cbr_variante_penetracion':{f'p{p}':{f'm{i}_dial':mm*(20-i) for i in range(1,4)} for p,mm in enumerate(CV.PENETRACIONES)}}}

def main():
    for tipo in ['Anillo','Inalterada','A25']:
        assert not CV.validar(datos(tipo),resolver)[1]
        bad=datos(tipo);bad['general_fields'].pop('certificado_calibracion');assert CV.validar(bad,resolver)[1]
        for field,value in [('diametro_cm',0),('altura_util_cm',True),('peso_molde',-1),('correccion_origen_mm',8)]:
            bad=datos(tipo);bad['tables']['cbr_variante_moldes']['m1'][field]=value;assert CV.validar(bad,resolver)[1]
    with tempfile.TemporaryDirectory(prefix='grtc-cbrv1-') as tmp:
        root=Path(tmp);src=payload(root)
        lines=[json.loads(l) for l in src.read_text(encoding='utf8').splitlines()]
        prototype=next(l for l in lines if l.get('id')==506)
        for id_,tipo in enumerate(['Anillo','Inalterada','A25'],600):
            item=json.loads(json.dumps(prototype));item['id']=id_;item['datos_ensayo']=datos(tipo);lines.append(item)
        src.write_text('\n'.join(json.dumps(l) for l in lines),encoding='utf8');out=root/'variantes.xlsm'
        proc=subprocess.run([sys.executable,str(WORKER),'--payload',str(src),'--output',str(out)],capture_output=True,text=True,check=True)
        report=json.loads(proc.stdout);assert report['integrados']==10 and report['omitidos']==1,report
        with ZipFile(out) as z,ZipFile(PLANTILLA) as baseline:
            routes=ruta_hojas(z)
            assert all(n in routes for n in ['CBR Anillo 600','CBR Inalterado 601','CBR A25 602'])
            for name in ['CBR Anillo 600','CBR Inalterado 601','CBR A25 602']:
                xml=z.read(routes[name]).decode();assert 'CERT-FIXTURE-2026' in xml
                assert 'Ranraccasa' not in xml and 'Paccaretambo' not in xml
                assert '<f' in xml
                if 'Inalterado' in name:
                    assert 'direct_kg' in xml and '0.453592' not in xml
                else:
                    assert '0.453592' in xml
            charts=[p for p in z.namelist() if p.startswith('xl/charts/grtc_anexo_') and p.endswith('.xml')]
            assert charts,'Curvas originales clonadas'
            propias=[p for p in charts if p.endswith('_curva.xml')]
            assert len(propias)==3,'Cada variante requiere curva XY propia'
            mapa=z.read(routes['_MAPA']).decode()
            assert 'CBR Anillo 600!EA9' in mapa and 'CBR Inalterado 601!M18' in mapa and 'CBR A25 602!E48' in mapa
            for p in charts:
                xml=z.read(p).decode();assert 'numCache' not in xml
                assert 'CBR ' in xml,('Gráfico no vinculado a clon',p)
            for part in baseline.namelist():
                if part.endswith('vbaProject.bin') or part.startswith(('xl/media/','xl/drawings/','xl/charts/')):
                    assert hashlib.sha256(z.read(part)).digest()==hashlib.sha256(baseline.read(part)).digest(),part
        if '--excel' in sys.argv:
            import win32com.client
            xl=win32com.client.DispatchEx('Excel.Application');xl.Visible=False;xl.DisplayAlerts=False;xl.EnableEvents=False;xl.AutomationSecurity=3
            books=[]
            try:
                actual=xl.Workbooks.Open(str(out.resolve()),UpdateLinks=0,ReadOnly=True);books.append(actual)
                original=xl.Workbooks.Open(str(RAIZ/'backend/templates/maestro_mtc_original.xlsm'),0,True);books.append(original)
                anillo=actual.Worksheets('CBR Anillo 600');ref=original.Worksheets('Cbr (ANILLO)')
                for cell in ['E19','E20','E22','E24','E25','E26','G19','G20','G22','G24','G25','G26']:
                    ref.Range(cell).Value=anillo.Range(cell).Value
                ref.Range('AA35').Value=5;ref.Range('AL24').Value=4.96;ref.Range('E48').Value=.635*19
                a25=actual.Worksheets('CBR A25 602');r25=original.Worksheets('Cbr_A25')
                for cell,val in {'S15':1,'Y63':1,'Y65':.001,'Z65':5,'AA65':0,'AI43':4.96,'E49':.635*19}.items():r25.Range(cell).Value=val
                xl.CalculateFullRebuild()
                for cell in ['E23','E29','E30','G23','G29','G30','F48']:
                    a=anillo.Range(cell).Value;b=ref.Range(cell).Value
                    assert isinstance(a,(int,float)) and isinstance(b,(int,float)) and abs(a-b)<1e-8,(cell,a,b)
                a=a25.Range('F49').Value;b=r25.Range('F49').Value;assert abs(a-b)<1e-8,('A25 presión',a,b)
                inal=actual.Worksheets('CBR Inalterado 601')
                assert abs(inal.Range('N19').Value-(.635*19)/(math.pi*4.96**2/4))<1e-8
                assert anillo.Range('EA56').Value>0 and a25.Range('EA56').Value>0 and inal.Range('O48').Value>0
                # Edición real: negativo, cero y certificado ausente invalidan.
                anillo.Range('E48').Value=-1;anillo.Calculate();assert anillo.Range('F48').Value in (None,'')
                anillo.Range('E48').Value=.635*19;anillo.Range('EA2').Value=0;anillo.Calculate();assert anillo.Range('F48').Value in (None,'')
                anillo.Range('EA2').Value=math.pi*4.96**2/4;anillo.Range('EA9').Value='';anillo.Calculate();assert anillo.Range('F48').Value in (None,'')
                inal.Range('EA29').Value=-1;inal.Calculate();assert inal.Range('E23').Value in (None,'')
                a25.Range('EA57').Value='No';a25.Calculate();assert a25.Range('EA56').Value in (None,'') and a25.Range('P99').Value in (None,'')
                print('PASS Excel nativo 8 comparaciones original, Inalterado direct_kg, adopción y edits negativos/cero/certificado')
            finally:
                for book in books:book.Close(False)
                xl.Quit()
        print('PASS contrato 3 variantes, incompletos, clones/curvas propias y hashes VBA/dibujos/gráficos/medios')

if __name__=='__main__':main()
