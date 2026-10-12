# -*- coding: utf-8 -*-
"""Regresión reproducible ABC del maestro; --excel añade recálculo nativo."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend' / 'python_worker'))
import proctor_abc_maestro as PA
from excel_maestro import resolver

PLANTILLA = ROOT / 'backend' / 'templates' / 'maestro_integrado.xlsm'
WORKER = ROOT / 'backend' / 'python_worker' / 'excel_maestro.py'


def referencia_grilla(humedades, densidades):
    """Referencia Python independiente: Lagrange, 201 nodos y guarda P0."""
    assert len(humedades) == len(densidades) == 4
    assert len(set(humedades)) == 4
    lo=min(humedades); hi=max(humedades)
    span=hi-lo
    inicio=lo-0.05*span
    puntos=[]
    for i in range(201):
        w=inicio+(1.1*span)*i/200
        dens=sum(densidades[j]*math.prod(
            (w-humedades[k])/(humedades[j]-humedades[k])
            for k in range(4) if k!=j) for j in range(4))
        puntos.append((w,dens))
    # Igual que MATCH(MAX(...)): primer máximo en empate.
    mejor=max(range(201),key=lambda i:puntos[i][1])
    w,d=puntos[mejor]
    if not lo<w<hi:
        return None
    return w,d


def datos(metodo, retenidos, plano=False, especificado=None):
    nominal = 15.24 if metodo == 'C' else 10.16
    volumen = 3.141592653589793 * nominal**2 * 12 / 4
    general = {'retenido_n4': retenidos[0], 'retenido_3_8': retenidos[1],
               'retenido_3_4': retenidos[2],
               'metodo_especificado': especificado or metodo,
               'codigo_molde': f'MOL-{metodo}',
               'golpes_por_capa': 56 if metodo == 'C' else 25,
               'numero_capas': 5, 'masa_martillo_lb': 10,
               'diametro_cm': nominal, 'altura_cm': 12}
    valores = {}
    for i, (hum, densidad) in enumerate(zip((6,8,10,12),(1.72,1.82,1.90,1.84)),1):
        valores[f'm{i}'] = (
            {'masa_molde': 5000, 'masa_suelo_humedo_molde': round(5000+volumen*densidad*(1+hum/100),4)},
            {'capsula_nro':f'C{i}', 'masa_capsula':20,
             'masa_capsula_suelo_humedo': 120+hum,
             'masa_capsula_suelo_seco':120})
    if plano:
        salida = {'general_fields.'+k:v for k,v in general.items()}
        for i,(m,h) in enumerate(valores.values(),1):
            for k,v in m.items(): salida[f'tables.datos_ensayo.m{i}.{k}']=v
            for k,v in h.items(): salida[f'tables.calculo_humedad.m{i}.{k}']=v
    else:
        salida = {'general_fields':general,
                  'tables':{'datos_ensayo':{},'calculo_humedad':{}}}
        for i,(m,h) in enumerate(valores.values(),1):
            salida['tables']['datos_ensayo'][f'm{i}']=m
            salida['tables']['calculo_humedad'][f'm{i}']=h
    return salida


def fixture(path, numero_calicatas=20):
    proyecto={'id':7,'nombre_proyecto':'Prueba Proctor ABC', 'solicitante':'GRTC'}
    tramo={'id':104,'codigo':'CU-104','nombre':'Tramo laboratorio'}
    casos = [('A',(10,5,2),False,'Automatico'),
             ('B',(35,15,4),True,'Automatico'),
             ('C',(45,30,20),False,'C'),
             ('C',(10,5,2),True,'C')]
    lineas=[{'kind':'meta','proyecto':proyecto,'tramo':tramo}]
    for i in range(5):
        cal={'id':100+i,'codigo':f'C-{i+1:02}','nombre':f'C-{i+1:02}',
             'lado':'D','parent_type':'progresiva'}
        estrato={'id':200+i,'orden':1,'cota_inicial':0,'cota_final':1,'nombre':'E-1'}
        lineas.append({'kind':'calicata','calicata':cal,'estratos':[estrato],'tramo':tramo})
        caso=casos[i] if i < 4 else ('A',(40,30,30),False,'A')
        ensayo={'kind':'ensayo','id':501+i,'tipo_ensayo':1,'config_key':'proctor',
                'datos_ensayo':datos(*caso[:3],especificado=caso[3]),
                'resultado':{'results':{'proctor_abc':{'metodo':caso[0]}}},
                'fecha':'2026-10-12','estado':'Completado', 'calicata':cal,
                'estrato':estrato,'tramo':tramo}
        lineas.append(ensayo)
    # Un maestro de proyecto representativo mantiene otras calicatas sin ABC;
    # permite detectar también colisiones de índices con fichas independientes.
    for i in range(5,numero_calicatas):
        lineas.append({'kind':'calicata',
                       'calicata':{'id':100+i,'codigo':f'C-{i+1:02}',
                                   'nombre':f'C-{i+1:02}','lado':'D','parent_type':'progresiva'},
                       'estratos':[{'id':200+i,'orden':1,'cota_inicial':0,
                                    'cota_final':1,'nombre':'E-1'}], 'tramo':tramo})
    path.write_text('\n'.join(json.dumps(x,ensure_ascii=False) for x in lineas),encoding='utf-8')


def run_excel(path):
    import win32com.client
    xl=win32com.client.DispatchEx('Excel.Application')
    xl.Visible=False;xl.DisplayAlerts=False;xl.EnableEvents=False;xl.AutomationSecurity=3
    libro=None
    try:
        libro=xl.Workbooks.Open(str(path.resolve()),UpdateLinks=0,ReadOnly=False,
                               IgnoreReadOnlyRecommended=True,AddToMru=False)
        xl.CalculateFullRebuild()
        for i, esperado in [(501,'A'),(502,'B'),(503,'C'),(504,'C')]:
            hoja=libro.Worksheets(f'Proctor ABC {i}')
            assert hoja.Range('F9').Value == esperado,(i,'método',hoja.Range('F9').Value)
            assert abs(hoja.Range('L13').Value - (2189 if esperado == 'C' else 973)) < 100, i
            densidad=hoja.Range('B32').Value; hum=hoja.Range('E32').Value
            assert isinstance(densidad,(int,float)) and 1.85<densidad<2.0,(i,densidad)
            assert isinstance(hum,(int,float)) and 8<hum<12,(i,hum)
            xs=list(hoja.Range('B29:E29').Value[0])
            ys=list(hoja.Range('B30:E30').Value[0])
            previsto=referencia_grilla(xs,ys)
            assert previsto is not None,i
            assert abs(hum-previsto[0])<1e-7,(i,'OCH',hum,previsto)
            assert abs(densidad-previsto[1])<1e-5,(i,'MDS',densidad,previsto)
            assert abs(hoja.Range('J41').Value-(min(xs)-0.05*(max(xs)-min(xs))))<1e-7
            assert abs(hoja.Range('J241').Value-(max(xs)+0.05*(max(xs)-min(xs))))<1e-7
            assert hoja.Range('B45').Value.startswith('P0 PROVISIONAL'),i
            assert len(hoja.ChartObjects())==1, (i,'curva')
            print(f'Excel {i}: método {esperado}, MDS {densidad:.5f}, OCH {hum:.3f} %, '
                  'malla 201 cotejada con Python y curva XY')
        hoja=libro.Worksheets('Proctor ABC 501')
        hoja.Range('B8').Value=101
        xl.CalculateFullRebuild()
        assert hoja.Range('F9').Value in (None,'')
        assert hoja.Range('B32').Value in (None,'')
        print('Excel: rango inválido tras edición -> método y MDS vacíos')
        hoja.Range('B8').Value=10
        # Una humedad duplicada hace imposible el polinomio cúbico: no aplicar
        # fallback ni mostrar densidad calculada con datos inventados.
        capsula_c=hoja.Range('C23').Value
        hoja.Range('C23').Value=hoja.Range('B23').Value
        xl.CalculateFullRebuild()
        assert hoja.Range('B32').Value in (None,'')
        assert hoja.Range('E32').Value in (None,'')
        assert 'NO CALCULABLE' in hoja.Range('B45').Value
        hoja.Range('C23').Value=capsula_c
        # Caso adverso: densidad seca crece hasta el final del tramo medido.
        # La extensión del 5% tendría un máximo extrapolado en el extremo,
        # pero el contrato provisional no puede publicarlo como MDS/OCH.
        volumen=hoja.Range('L13').Value
        for col,w,d in zip('BCDE',(6,8,10,12),(1.65,1.72,1.79,1.86)):
            hoja.Range(f'{col}20').Value=5000+volumen*d*(1+w/100)
        xl.CalculateFullRebuild()
        actual_x=list(hoja.Range('B29:E29').Value[0])
        actual_y=list(hoja.Range('B30:E30').Value[0])
        assert referencia_grilla(actual_x,actual_y) is None,(actual_x,actual_y)
        assert hoja.Range('B32').Value in (None,'')
        assert hoja.Range('E32').Value in (None,'')
        assert 'FUERA DE HUMEDADES MEDIDAS' in hoja.Range('B45').Value
        # Más importante que descartar extremos: rechazar incluso el máximo
        # que esté DENTRO de la extensión ±5%, pero FUERA de las mediciones.
        for col,w in zip('BCDE',(6,8,10,12)):
            dens=2.0-0.008*(w-12.08)**2
            hoja.Range(f'{col}20').Value=5000+volumen*dens*(1+w/100)
        xl.CalculateFullRebuild()
        rej=list(hoja.Range('K41:K241').Value)
        idx=max(range(201),key=lambda p:rej[p][0])
        assert 0<idx<200,idx  # No es un extremo artificial de la grilla.
        assert hoja.Range(f'J{41+idx}').Value>max(
            hoja.Range('B29:E29').Value[0])
        assert hoja.Range('B32').Value in (None,'')
        assert hoja.Range('E32').Value in (None,'')
        assert 'FUERA DE HUMEDADES MEDIDAS' in hoja.Range('B45').Value
        print('Excel: duplicados, máximo en extremo y máximo extrapolado '
              'dentro de la grilla -> MDS/OCH vacíos con aviso')
    finally:
        if libro is not None: libro.Close(SaveChanges=False)
        xl.Quit()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--excel',action='store_true')
    parser.add_argument('--debug-out',type=Path,help='Guardar copia sintética fuera del repositorio para diagnóstico')
    parser.add_argument('--calicatas',type=int,choices=(5,20),default=20,
                        help='Cinco calicatas mínimas o veinte para regresión ampliada')
    args=parser.parse_args()
    # Ensayos que no reúnen evidencia no pueden entrar por el formato antiguo.
    valido = datos('A',(10,5,2))
    for cambio,mensaje in [
        (lambda d:d['general_fields'].update(retenido_n4=101),'retenido >100'),
        (lambda d:d['general_fields'].update(retenido_3_4=30),'borde 30'),
        (lambda d:d['general_fields'].update(retenido_3_4=31),'retenido >30'),
        (lambda d:d['general_fields'].update(retenido_3_8=12),'gradación incoherente'),
        (lambda d:d['general_fields'].update(diametro_cm=0),'molde inexistente'),
        (lambda d:d['general_fields'].pop('metodo_especificado'),'sin método'),
        (lambda d:d['tables']['calculo_humedad']['m4'].pop('masa_capsula'),'sin tara'),
        (lambda d:d['general_fields'].update(golpes_por_capa=56),'golpes incompatibles'),
        (lambda d:d['tables']['calculo_humedad']['m2'].update(
            masa_capsula_suelo_humedo=126),'humedades duplicadas'),
    ]:
        d=copy.deepcopy(valido)
        cambio(d)
        contrato,errores=PA.validar(d,{},resolver)
        assert contrato is None and errores, mensaje
    assert PA.validar(valido,{'results':{'proctor_abc':{'metodo':'C'}}},resolver)[0] is None
    assert PA.validar(datos('A',(10,5,2),plano=True),{},resolver)[0]['metodo']=='A'
    assert PA.validar(datos('A',(20,15,5),especificado='Automatico'),{},resolver)[0]['metodo']=='A'
    assert PA.validar(datos('B',(21,20,5),especificado='Automatico'),{},resolver)[0]['metodo']=='B'
    assert PA.validar(datos('C',(50,40,29.9),especificado='Automatico'),{},resolver)[0]['metodo']=='C'
    print('PASS: entradas planas/anidadas, nueve rechazos, gradación A/B/C y método histórico discordante')
    with tempfile.TemporaryDirectory(prefix='pr-abc-maestro-') as carpeta:
        tmp=Path(carpeta);entrada=tmp/'payload.ndjson';salida=tmp/'maestro.xlsm'
        fixture(entrada,args.calicatas)
        proceso=subprocess.run([sys.executable,str(WORKER),'--payload',str(entrada),
                                '--output',str(salida),'--plantilla',str(PLANTILLA)],
                               capture_output=True,text=True,timeout=180)
        assert proceso.returncode==0,(proceso.stderr,proceso.stdout[-1500:])
        if args.debug_out:
            shutil.copy2(salida,args.debug_out)
        resumen=json.loads(proceso.stdout.strip().splitlines()[-1])
        assert resumen['integrados']==4 and resumen['omitidos']==1,resumen
        assert 'Proctor ABC' in resumen['tipos_pendientes'],resumen
        assert any('30' in av and '504' not in av for av in resumen['avisos']),resumen['avisos']
        with ZipFile(PLANTILLA) as original,ZipFile(salida) as generado:
            assert generado.testzip() is None
            for nombre in original.namelist():
                if nombre.endswith('vbaProject.bin') or nombre.startswith(('xl/media/','xl/drawings/','xl/charts/')):
                    assert hashlib.sha256(original.read(nombre)).digest()==hashlib.sha256(generado.read(nombre)).digest(),nombre
            charts=[n for n in generado.namelist() if n.endswith('_proctor.xml') and 'charts/' in n]
            assert len(charts)==4,charts
        wb=load_workbook(salida,keep_vba=True,read_only=False)
        assert 'F_PR' in wb.sheetnames and 'Proctor ABC 501' in wb.sheetnames
        assert 'Proctor ABC 505' not in wb.sheetnames
        for numero,metodo in [(501,'A'),(502,'B'),(503,'C'),(504,'C')]:
            h=wb[f'Proctor ABC {numero}']
            assert h['B9'].value in ('A','B','C','Automatico')
            assert h['F9'].value.startswith('=') and h['B35'].value.startswith('=')
            assert h['B32'].value.startswith('=') and h['E32'].value.startswith('=')
            assert h['J41'].value.startswith('=') and h['K241'].value.startswith('=')
            assert 'MATCH(' in h['B32'].value and 'INDEX(' in h['B32'].value
            assert 'P0 PROVISIONAL' in h['B45'].value
            assert len(h._charts)==1,(numero,len(h._charts))
        assert any('proctorvar_abc' in str(c.value) for row in wb['_MAPA'] for c in row)
        with ZipFile(salida) as zip_archivo:
            from lxml import etree as E
            from excel_maestro import ruta_hojas
            raiz=E.fromstring(zip_archivo.read(ruta_hojas(zip_archivo)['_MAPA']))
            dim=raiz.find('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}dimension')
            assert dim is not None and int(dim.get('ref').split(':')[-1].strip('ABCDEFGHIJKLMNOPQRSTUVWXYZ')) >= wb['_MAPA'].max_row
        wb.close()
        print('PASS: 4 ensayos ABC, 1 inválido 30% omitido con aviso, malla 201, '
              'fórmulas y cartas XY, hashes VBA/partes originales')
        if args.excel:run_excel(salida)
    print('PASS Proctor ABC del maestro')


if __name__=='__main__':main()
