"""Regresión de apertura Excel nativa con 1-5 calicatas y filas vacías MTC.

Genera cargas sintéticas temporales, no toca el baseline ni guarda libros COM.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import hashlib
import subprocess
import sys
import win32com.client
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'/'xlsm_builder'))
from probar_maestro_proctor_abc import fixture,WORKER,PLANTILLA

xl=win32com.client.DispatchEx('Excel.Application')
xl.Visible=False;xl.DisplayAlerts=False;xl.EnableEvents=False;xl.AutomationSecurity=3
try:
    with TemporaryDirectory(prefix='abc-diagnostico-') as temp:
        root=Path(temp)
        for numero,con_abc in [(1,False)]+[(i,True) for i in (1,2,3,4,5,10,15,20)]:
            etiqueta=f'{numero}-'+('abc' if con_abc else 'vacio')
            payload=root/f'{etiqueta}.ndjson'
            fixture(payload,numero_calicatas=max(numero,5))
            original=[json.loads(line) for line in payload.read_text(encoding='utf-8').splitlines()]
            cortado=[r for r in original if r.get('kind')=='meta' or
                     ((r.get('calicata') or {}).get('id') is not None and
                      (r.get('calicata') or {}).get('id')<100+numero and
                      (con_abc or r.get('kind')!='ensayo'))]
            payload.write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in cortado),encoding='utf-8')
            path=root/f'{etiqueta}.xlsm'
            proceso=subprocess.run([sys.executable,str(WORKER),'--payload',str(payload),
                                    '--output',str(path),'--plantilla',str(PLANTILLA)],
                                   capture_output=True,text=True)
            assert proceso.returncode==0,(etiqueta,proceso.stderr[-400:])
            resumen=json.loads(proceso.stdout.strip().splitlines()[-1])
            assert resumen['calicatas']==numero,etiqueta
            assert resumen['integrados']==(min(numero,4) if con_abc else 0),resumen
            with ZipFile(path) as generado,ZipFile(PLANTILLA) as base:
                assert generado.testzip() is None
                assert hashlib.sha256(base.read('xl/vbaProject.bin')).digest()==hashlib.sha256(generado.read('xl/vbaProject.bin')).digest(),etiqueta
            libro=None
            try:
                libro=xl.Workbooks.Open(str(path),UpdateLinks=0,ReadOnly=True,IgnoreReadOnlyRecommended=True,AddToMru=False)
                xl.CalculateFullRebuild()
                assert libro.Worksheets('TRAMO').Range('A2').Value=='CU104'
                assert str(libro.Worksheets('BD_PR').Range('A2').Value).startswith('CU104')
                assert libro.Worksheets('BD_PR').Cells(numero+2,1).Value in (None,'')
                assert libro.Worksheets('BD_PR_PE').Cells(numero+2,1).Value in (None,'')
                if con_abc:
                    assert libro.Worksheets('Proctor ABC 501').Range('F9').Value=='A'
                    assert isinstance(libro.Worksheets('Proctor ABC 501').Range('B32').Value,(int,float))
                print('PASS Excel nativo',etiqueta,libro.Worksheets.Count,'hojas; sin claves fantasma',flush=True)
            finally:
                if libro is not None:libro.Close(False)
finally:
    xl.Quit()
