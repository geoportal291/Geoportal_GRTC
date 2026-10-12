"""Regresión de capacidad real: fórmulas y enlaces más allá de 15 calicatas."""
import json,tempfile,subprocess,sys,hashlib,copy
from pathlib import Path
from zipfile import ZipFile
from probar_maestro_worker import payload,WORKER,PLANTILLA,RAIZ
sys.path.insert(0,str(RAIZ/'backend/python_worker'))
from excel_maestro import ruta_hojas,HojaXML

def main():
    with tempfile.TemporaryDirectory(prefix='grtc-capacidad-') as tmp:
        root=Path(tmp);src=payload(root)
        base=[json.loads(l) for l in src.read_text(encoding='utf8').splitlines()]
        meta=next(x for x in base if x['kind']=='meta')
        original=next(x for x in base if x['kind']=='calicata')
        for count in (20,867):
            records=[meta]
            for i in range(count):
                item=copy.deepcopy(original);item['calicata'].update(id=100+i,codigo=f'C-{i+1}',nombre=f'C-{i+1}')
                item['tramo']=dict(item['tramo'],id=10 if i<count//2 else 20,codigo='CU104' if i<count//2 else 'CU105')
                item['estratos']=[];records.append(item)
            src.write_text('\n'.join(json.dumps(x) for x in records),encoding='utf8');out=root/f'capacidad-{count}.xlsm'
            run=subprocess.run([sys.executable,str(WORKER),'--payload',str(src),'--output',str(out)],capture_output=True,text=True,check=True)
            assert json.loads(run.stdout)['calicatas']==count
            with ZipFile(out) as z,ZipFile(PLANTILLA) as baseline:
                routes=ruta_hojas(z);sheets={n:HojaXML(z.read(routes[n]),n) for n in ['BD_PR','BD_PR_PE','BD_ENS','TRAMO_PE','F_GR','Registro']}
                for row in (2,16,17,count+1):
                    for name in ('BD_PR','BD_PR_PE'):
                        assert sheets[name].tiene_formula(1,row),(name,row)
                        assert sheets[name].celdas[(1,row)].get('s') is not None
                    assert sheets['BD_PR_PE'].tiene_formula(2,row)
                    assert sheets['BD_ENS'].tiene_formula(1,row+1)
                last=sheets['BD_PR'].celdas[(1,count+1)].find('m:f',sheets['BD_PR'].ns).text
                assert 'TRAMO!$A$3' in last and f'D{count+1}' in last,last
                assert sheets['BD_PR'].valor(4,count+1)==str(100+count-1)
                for name in ('F_GR','Registro'):
                    formulae=[c.find('m:f',sheets[name].ns).text or '' for c in sheets[name].celdas.values() if c.find('m:f',sheets[name].ns) is not None]
                    assert any(f'$AA${count+1}' in f and 'BD_PR' in f for f in formulae),name
                for part in baseline.namelist():
                    if part.endswith('vbaProject.bin') or part.startswith(('xl/charts/','xl/drawings/','xl/media/')):
                        assert hashlib.sha256(z.read(part)).digest()==hashlib.sha256(baseline.read(part)).digest(),part
            print(f'PASS {count} calicatas / 2 tramos: claves, estilos, espejo perfil, BD_ENS, búsquedas y hashes')
            if '--excel' in sys.argv and count==867:
                import win32com.client
                xl=win32com.client.DispatchEx('Excel.Application');xl.Visible=False;xl.DisplayAlerts=False;xl.EnableEvents=False;xl.AutomationSecurity=3;book=None
                try:
                    book=xl.Workbooks.Open(str(out.resolve()),UpdateLinks=0,ReadOnly=True)
                    xl.CalculateFullRebuild()
                    bd=book.Worksheets('BD_PR');perfil=book.Worksheets('BD_PR_PE');ens=book.Worksheets('BD_ENS')
                    for row in (2,16,17,868):
                        expected=('CU104' if row-2<count//2 else 'CU105')+str(1000000+100+row-2)
                        assert bd.Range(f'A{row}').Value==expected,(row,bd.Range(f'A{row}').Value,expected)
                        assert perfil.Range(f'A{row}').Value==expected
                        assert perfil.Range(f'D{row}').Value==100+row-2
                        assert ens.Range(f'A{row+1}').Value==expected
                    print('PASS Excel nativo Open normal: claves/tramos/espejos/inventario hasta fila868')
                finally:
                    if book is not None:book.Close(False)
                    xl.Quit()
if __name__=='__main__':main()
