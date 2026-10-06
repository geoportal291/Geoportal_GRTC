"""Extiende la plantilla integrada con formatos nativos institucionales.

COM aislado y macros deshabilitadas; jamás abre originales para escritura.
No cambia AccessVBOM ni opciones de seguridad del usuario.
"""
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
import json
import tempfile
import shutil
import sys
import win32com.client

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'/'python_worker'))
import maestro_mapeo as M
from excel_maestro import ruta_hojas, NS_MAIN


def main():
    base=ROOT/'backend'/'templates'/'maestro_integrado.xlsm'
    with tempfile.TemporaryDirectory(prefix='grtc-base-anexos-') as tmp:
        backup=Path(tmp)/base.name
        shutil.copy2(base,backup)
        excel=win32com.client.DispatchEx('Excel.Application')
        excel.Visible=False
        excel.DisplayAlerts=False
        excel.EnableEvents=False
        excel.AutomationSecurity=3
        wb=None
        try:
            wb=excel.Workbooks.Open(str(backup),UpdateLinks=0,ReadOnly=False,IgnoreReadOnlyRecommended=True,AddToMru=False)
            for key,(sheet,file,prefix) in M.ANEXOS.items():
                if sheet in [s.Name for s in wb.Worksheets]: continue
                report=excel.Workbooks.Open(str(ROOT/'backend'/'templates'/file),UpdateLinks=0,ReadOnly=True,AddToMru=False)
                try:
                    before=wb.Worksheets.Count
                    nombres_antes={s.Name for s in wb.Worksheets}
                    # Dispatch dinámico Excel ignora el keyword After.
                    report.Worksheets('Reporte').Copy(None,wb.Worksheets(wb.Worksheets.Count))
                    if wb.Worksheets.Count!=before+1: raise RuntimeError('No se copió la hoja al maestro')
                    nuevas=[s for s in wb.Worksheets if s.Name not in nombres_antes]
                    if len(nuevas)!=1: raise RuntimeError('Identidad de hoja copiada ambigua')
                    copied=nuevas[0]
                    copied.Name=sheet
                    copied.Visible=0
                finally: report.Close(False)
            if '_MAPA' in [s.Name for s in wb.Worksheets]:
                mapa=wb.Worksheets('_MAPA')
                mapa.Cells.ClearContents()
            else:
                mapa=wb.Worksheets.Add(None,wb.Worksheets(wb.Worksheets.Count))
                mapa.Name='_MAPA'
            mapa.Range('A1:D1').Value=(('tipo','ruta','hoja','columna'),)
            filas=[]
            for tipo,celdas in M.MAPEO_ENSAYOS.items():
                for c in celdas:
                    ruta=('' if c['tabla']=='general_fields' else 'tables.')+c['tabla']+'.'+c['campo']
                    filas.append((tipo,ruta,c['hoja'],c['columna']))
            for key,(sheet,file,prefix) in M.ANEXOS.items():
                with ZipFile(ROOT/'backend'/'templates'/file) as z:
                    routes=ruta_hojas(z)
                    root=E.fromstring(z.read(routes['_MAPA']))
                    for row in root.findall(f'.//{{{NS_MAIN}}}row')[1:]:
                        vals=[''.join(c.itertext()) for c in row.findall(f'{{{NS_MAIN}}}c')]
                        # Los .xlsm de informes escriben cadenas inline.
                        if len(vals)>=2: filas.append((key,vals[0],sheet,vals[1]))
            mapa.Range(mapa.Cells(2,1),mapa.Cells(len(filas)+1,4)).Value=tuple(filas)
            mapa.Visible=0
            if not all(sheet in [s.Name for s in wb.Worksheets] for sheet,_,_ in M.ANEXOS.values()):
                raise RuntimeError('Faltan formatos de anexos antes de guardar')
            wb.Save()
            wb.Close(False)
            wb=None
        finally:
            if wb is not None: wb.Close(False)
            excel.Quit()
        shutil.copy2(backup,base)
    print(json.dumps({'ok':True,'anexos':list(M.ANEXOS),'mapa':len(filas)}))


if __name__=='__main__': main()
