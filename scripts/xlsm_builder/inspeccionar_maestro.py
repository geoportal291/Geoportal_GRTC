"""Inspección COM aislada: macros deshabilitadas, originales solo lectura."""
from pathlib import Path
import json
import win32com.client

ROOT=Path(__file__).resolve().parents[2]
excel=win32com.client.DispatchEx('Excel.Application')
excel.Visible=False
excel.DisplayAlerts=False
excel.EnableEvents=False
excel.AutomationSecurity=3
try:
    for name in ['maestro_mtc_original.xlsm','perfil_original.xlsm']:
        wb=excel.Workbooks.Open(str(ROOT/'backend'/'templates'/name),UpdateLinks=0,ReadOnly=True,IgnoreReadOnlyRecommended=True,AddToMru=False)
        try:
            print(name,json.dumps({'sheets':[(s.Name,s.CodeName) for s in wb.Worksheets],
                'components':[(c.Name,c.Type,c.CodeModule.CountOfLines) for c in wb.VBProject.VBComponents]},ensure_ascii=False))
        finally: wb.Close(False)
finally: excel.Quit()
