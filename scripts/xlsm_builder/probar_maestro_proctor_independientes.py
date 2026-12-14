"""Regresión: volumen calibrado, muestras independientes, versiones e índice."""
import copy
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from openpyxl import load_workbook
from probar_maestro_worker import payload, WORKER, PLANTILLA


def main():
    with tempfile.TemporaryDirectory(prefix='mtc-proctor-independientes-') as tmp:
        tmp=Path(tmp)
        original=[json.loads(line) for line in payload(tmp).read_text(encoding='utf-8').splitlines()]
        base=next(r for r in original if r.get('id')==502)
        cal=next(r for r in original if r.get('kind')=='calicata')
        registros=[original[0]]
        ensayos=[]
        for i in range(65):
            c=copy.deepcopy(cal);c['calicata']['id']=100+i
            c['calicata']['codigo']=f'{i}+000';c['estratos']=[copy.deepcopy(base['estrato'])]
            c['estratos'][0]['id']=i+1;c['estratos'][0]['orden']=1
            registros.append(c)
            e=copy.deepcopy(base);e['id']=1000+i;e['calicata']=c['calicata'];e['estrato']=c['estratos'][0]
            e['identificador']=str(i+1);e['fecha']='2026-10-13'
            e['datos_ensayo']['general_fields'].update(volumen_cm3=2120+i/100,diametro_cm=15.24,altura_cm=11.255)
            ensayos.append(e)
        # Mismo estrato, otro ensayo con sus entradas y volumen diferentes.
        independiente=copy.deepcopy(ensayos[32]);independiente['id']=2000;independiente['identificador']='29'
        independiente['datos_ensayo']['general_fields']['volumen_cm3']=2145.125
        for punto in independiente['datos_ensayo']['tables']['datos_ensayo'].values():
            punto['masa_suelo_humedo_molde']+=100
        ensayos.append(independiente)
        historico=copy.deepcopy(ensayos[0]);historico['id']=900;historico['fecha']='2025-01-01'
        ensayos.append(historico)
        # El volumen puede estar disponible sin dimensiones.
        for k in ('diametro_cm','altura_cm'): ensayos[1]['datos_ensayo']['general_fields'].pop(k)
        p=tmp/'prueba.ndjson';p.write_text('\n'.join(json.dumps(x) for x in registros+ensayos),encoding='utf-8')
        out=tmp/'maestro.xlsm'
        proc=subprocess.run([sys.executable,str(WORKER),'--payload',str(p),'--output',str(out),
                             '--plantilla',str(PLANTILLA)],capture_output=True,text=True,timeout=300)
        assert proc.returncode==0,proc.stderr
        resumen=json.loads(proc.stdout)
        assert resumen['integrados']==66 and resumen['omitidos']==1,resumen
        w=load_workbook(out,read_only=True,keep_vba=True,data_only=False)
        assert len(list(w['Indice ensayos'].values))==67
        assert {r[0] for r in list(w['Indice ensayos'].values)[1:]}==set(range(1000,1065))|{2000}
        assert [w['PR_DE_BD'].cell(i+3,17).value for i in range(65)]==[2120+i/100 for i in range(65)]
        assert w['PR_DE_BD']['O4'].value is None and w['PR_DE_BD']['P4'].value is None
        anexo=w['Proctor 2000']
        assert anexo['AQ3'].value==2145.125
        assert 'Res!' not in anexo['C2'].value
        for campo in ('PR_DE_BD','PR_HU_BD'):
            assert not any(c.data_type=='f' and campo+'!' in c.value for row in anexo for c in row)
        for ref in ('I6','K6','C8','I8','K8'):
            assert '$AA$66' in anexo[ref].value,(ref,anexo[ref].value)
        # Cada una de las 24 mediciones del anexo mantiene el valor propio.
        sys.path.insert(0,str(WORKER.parent));import maestro_mapeo as M;import excel_maestro as E
        for mapa in M.MAPEO_ENSAYOS['proctor']:
            raw=E.buscar_valor(independiente['datos_ensayo'],mapa,E.Avisos(),'proctor')
            expected=E.valor_numerico(raw,mapa['campo'])
            target=anexo.cell(3 if mapa['hoja']=='PR_DE_BD' else 5,26+mapa['columna']).value
            assert target==expected,(mapa,target,expected)
        res=[w['Res'].cell(i,20).value for i in range(1,165)]
        assert len([v for v in res if v is not None])==65
        assert all(v is None for v in res[65:])
        with zipfile.ZipFile(PLANTILLA) as a,zipfile.ZipFile(out) as b:
            assert a.read('xl/vbaProject.bin')==b.read('xl/vbaProject.bin')
            # Las partes gráficas originales y sus botones no se reescriben.
            for name in a.namelist():
                if name.startswith(('xl/drawings/','xl/charts/','xl/ctrlProps/')):
                    assert a.read(name)==b.read(name),name
        w.close()
        print(json.dumps({'ok':True,'integrados':66,'historicos':1,'muestras':65,
                          'anexo_mediciones':24,'volumen_explicito':True,'vba_y_dibujos_preservados':True}))


if __name__=='__main__': main()
