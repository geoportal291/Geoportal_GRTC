# -*- coding: utf-8 -*-
"""Prueba del worker excel_maestro.py con payload sintético.

Construye un NDJSON de ejemplo (1 tramo, 3 calicatas, 7 ensayos + 1 de cantera),
corre el worker sobre el maestro integrado limpio y verifica con openpyxl que
los valores quedaron en las celdas correctas y que ninguna fórmula fue
sobrescrita. PASS/FAIL por chequeo.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

RAIZ = Path(__file__).resolve().parents[2]
WORKER = RAIZ / 'backend' / 'python_worker' / 'excel_maestro.py'
PLANTILLA = RAIZ / 'backend' / 'templates' / 'maestro_integrado.xlsm'

PROYECTO = {'id': 7, 'nombre_proyecto': 'CARRETERA DE PRUEBA GRTC', 'solicitante': 'GRTC',
            'departamento': 'CUSCO', 'provincia': 'QUISPICANCHIS', 'distrito': 'OROPESA'}
TRAMO = {'id': 104, 'codigo': 'CU-104', 'nombre': 'TRAMO PRUEBA GRTC'}


def estrato(id_, orden, ini, fin, desc):
    return {'id': id_, 'orden': orden, 'cota_inicial': ini, 'cota_final': fin,
            'descripcion': desc, 'nombre': f'E-{orden}', 'parent_type': 'progresiva',
            'parent_id': 100}


def payload(tmp: Path):
    calicatas = [
        {'kind': 'calicata', 'calicata': {'id': 100, 'codigo': '0+100', 'nombre': '0+100',
                                          'descripcion': 'CEsp 1', 'lado': 'D',
                                          'coordenada_este': 249454.918, 'coordenada_norte': 8428292.2694,
                                          'fecha_ejecucion': '2026-09-15', 'parent_type': 'progresiva'},
         'estratos': [estrato(1, 1, 0.0, 0.4, 'Afirmado gradilla'), estrato(2, 2, 0.4, 0.9, 'Grava arena')],
         'tramo': TRAMO},
        {'kind': 'calicata', 'calicata': {'id': 101, 'codigo': '0+300', 'nombre': '0+300',
                                          'descripcion': None, 'lado': 'I',
                                          'coordenada_este': 249380.3991, 'coordenada_norte': 8427841.9672,
                                          'fecha_ejecucion': '2026-09-16', 'parent_type': 'progresiva'},
         'estratos': [estrato(3, 1, 0.0, 1.2, 'Arena limosa')],
         'tramo': TRAMO},
        {'kind': 'calicata', 'calicata': {'id': 102, 'codigo': '0+500', 'nombre': '0+500',
                                          'descripcion': 'CBR', 'lado': 'D',
                                          'coordenada_este': 249365.7411, 'coordenada_norte': 8427345.5568,
                                          'fecha_ejecucion': '2026-09-17', 'parent_type': 'progresiva'},
         'estratos': [estrato(4, 1, 0.0, 0.5, 'Relleno'), estrato(5, 2, 0.5, 1.0, 'Suelo de fundación'),
                      estrato(6, 3, 1.0, 2.5, 'Material de préstamo')],
         'tramo': TRAMO},
    ]
    mallas = ['malla_3p', 'malla_2p5', 'malla_2p', 'malla_1p5', 'malla_1p', 'malla_3p4',
              'malla_1p2', 'malla_3p8', 'malla_1p4', 'malla_04', 'malla_08', 'malla_10',
              'malla_16', 'malla_20', 'malla_30', 'malla_40', 'malla_50', 'malla_60',
              'malla_100', 'malla_140', 'malla_200']
    granulometria = {'general_fields': {'peso_total': 12272.0, 'peso_fraccion_fina': 988.0,
                                        'gradacion': 'Graduada'},
                     'tables': {'granulometria': {k: {'retenido': 100.0 + i} for i, k in enumerate(mallas)}}}
    limites = {'tables': {
        'limite_liquido': {'m0': {'golpes': 34, 'codigo': '14', 'tara': 14.12, 'humedo': 24.0, 'seco': 21.78},
                           'm1': {'golpes': 25, 'codigo': '115', 'tara': 13.83, 'humedo': 24.17, 'seco': 19.9}},
        'limite_plastico': {'m0': {'codigo': 'R1', 'tara': 1.5, 'humedo': 8.46, 'seco': 7.0},
                            'm1': {'codigo': 'R2', 'tara': 1.6, 'humedo': 9.02, 'seco': 7.4}}}}
    proctor = {'general_fields': {'codigo_molde': '101'},
               'tables': {'datos_ensayo': {f'm{i}': {'masa_molde': 5672.0,
                                                     'masa_suelo_humedo_molde': 10120.0 + i}
                                           for i in range(1, 5)},
                          'calculo_humedad': {f'm{i}': {'capsula_nro': f'C{i}',
                                                        'masa_capsula': 20.0 + i,
                                                        'masa_capsula_suelo_humedo': 120.0 + i,
                                                        'masa_capsula_suelo_seco': 110.0 + i}
                                              for i in range(1, 5)}}}
    gravedad = {'tables': {'picnometros': {'m1': {'masa_contenedor': 502.0, 'masa_contenedor_muestra': 653.98,
                                                  'masa_picnometro_agua_muestra': 651.6, 'temperatura': 21.0},
                                           'm2': {'masa_contenedor': 500.0, 'masa_contenedor_muestra': 648.9,
                                                  'masa_picnometro_agua_muestra': 650.2, 'temperatura': 21.0}}}}
    humedad = {'tables': {'humedades': {'m1': {'codigo': '22', 'peso_capsula': 155.3,
                                               'capsula_suelo_humedo': 2438.8, 'capsula_suelo_seco': 2136.9},
                                        'm2': {'codigo': '14', 'peso_capsula': 168.2,
                                               'capsula_suelo_humedo': 2105.8, 'capsula_suelo_seco': 1845.6}}}}

    def ensayo(id_, estrato, config_key, datos, calicata=None):
        return {'kind': 'ensayo', 'id': id_, 'tipo_ensayo': id_, 'config_key': config_key,
                'datos_ensayo': datos, 'resultado': {}, 'estado': 'Completado',
                'estrato': {**estrato}, 'calicata': (calicata or {}), 'tramo': TRAMO}

    ensayos = [
        ensayo(501, estrato(1, 1, 0.0, 0.4, ''), 'granulometria', granulometria,
               {'id': 100, 'codigo': '0+100', 'nombre': '0+100', 'lado': 'D', 'descripcion': 'CEsp 1',
                'coordenada_este': 1, 'coordenada_norte': 2, 'fecha_ejecucion': '2026-09-15',
                'parent_type': 'progresiva'}),
        ensayo(502, estrato(2, 2, 0.4, 0.9, ''), 'proctor', proctor,
               {'id': 100, 'codigo': '0+100', 'lado': 'D', 'descripcion': 'CEsp 1', 'parent_type': 'progresiva'}),
        ensayo(503, estrato(3, 1, 0.0, 1.2, ''), 'limites', limites,
               {'id': 101, 'codigo': '0+300', 'lado': 'I', 'descripcion': None, 'parent_type': 'progresiva'}),
        ensayo(504, estrato(4, 1, 0.0, 0.5, ''), 'gravedad_especifica', gravedad,
               {'id': 102, 'codigo': '0+500', 'lado': 'D', 'descripcion': 'CBR', 'parent_type': 'progresiva'}),
        ensayo(505, estrato(5, 2, 0.5, 1.0, ''), 'humedad', humedad,
               {'id': 102, 'codigo': '0+500', 'lado': 'D', 'descripcion': 'CBR', 'parent_type': 'progresiva'}),
        ensayo(506, estrato(6, 3, 1.0, 2.5, ''), 'cbr', {'tables': {}},
               {'id': 102, 'codigo': '0+500', 'lado': 'D', 'descripcion': 'CBR', 'parent_type': 'progresiva'}),
        ensayo(507, estrato(6, 3, 1.0, 2.5, ''), 'cono_arena', {'tables': {}},
               {'id': 102, 'codigo': '0+500', 'lado': 'D', 'descripcion': 'CBR', 'parent_type': 'progresiva'}),
        ensayo(508, {'id': 99, 'orden': 1, 'cota_inicial': 0, 'cota_final': 1},
               'granulometria', granulometria,
               {'id': 900, 'codigo': 'CANTERA X', 'lado': None, 'parent_type': 'cantera'}),
    ]
    ruta = tmp / 'payload.ndjson'
    lineas = [{'kind': 'meta', 'proyecto': PROYECTO, 'tramo': TRAMO}] + calicatas + ensayos
    ruta.write_text('\n'.join(json.dumps(l, ensure_ascii=False) for l in lineas), encoding='utf-8')
    return ruta


def main():
    fallos = []
    ok = lambda cond, msg: print(('PASS ' if cond else 'FAIL ') + msg) or (None if cond else fallos.append(msg))
    tmp = Path(tempfile.mkdtemp(prefix='grtc-maestro-test-'))
    try:
        payload_ruta = payload(tmp)
        salida = tmp / 'salida.xlsm'
        proc = subprocess.run([sys.executable, str(WORKER), '--payload', str(payload_ruta),
                               '--output', str(salida), '--plantilla', str(PLANTILLA)],
                              capture_output=True, text=True, timeout=300)
        print('worker stdout:', proc.stdout.strip()[:600])
        if proc.returncode != 0:
            print('worker stderr:', proc.stderr[-800:])
            print('FAIL worker terminó con error'); return 1
        resumen = json.loads(proc.stdout.strip().splitlines()[-1])
        ok(resumen['calicatas'] == 3, '3 calicatas procesadas')
        ok(resumen['ensayos'] == 7, f'7 ensayos de calicata procesados (cantera omitida) — {resumen["ensayos"]}')
        ok(resumen['integrados'] == 7 and resumen['omitidos'] == 1, 'integrados y omitidos contabilizados')
        ok(not resumen['tipos_pendientes'], 'familias del fixture integradas')

        wb = load_workbook(salida, data_only=False)
        ok('Cono 507' in wb.sheetnames and 'Avisos Geoportal' in wb.sheetnames,
           'anexo vivo cono y avisos visibles incluidos')
        tramo = wb['TRAMO']
        ok(tramo['A2'].value == 'CU104', f'TRAMO!A2 prefijo CU104 — {tramo["A2"].value}')
        ok(tramo['C2'].value == 'TRAMO PRUEBA GRTC', 'TRAMO!C2 nombre')
        ok(tramo['D2'].value == 'OROPESA', 'TRAMO!D2 distrito')
        ok(tramo['I2'].value == 'CARRETERA DE PRUEBA GRTC', 'TRAMO!I2 proyecto')

        bdpr = wb['BD_PR']
        ok(bdpr['C2'].value == 'C - 01', 'BD_PR!C2 numeral')
        ok(bdpr['D2'].value == 100, 'BD_PR!D2 id calicata')
        ok(str(bdpr['B2'].value)[:10] == '2026-09-15', 'BD_PR!B2 fecha')
        ok(bdpr['M2'].value == 0.0 and bdpr['N2'].value == 0.4, 'BD_PR estrato 1 profundidades')
        ok(bdpr['Q2'].value == 0.9, 'BD_PR!Q2 fin estrato 2')
        ok(bdpr['L2'].value == 2, 'BD_PR!L2 n° estratos')
        ok(bdpr['E3'].value == '0+300', 'BD_PR!E3 segunda calicata')
        ok(bdpr['M4'].value == 0.0 and bdpr['N4'].value == 0.5 and bdpr['Q4'].value == 1.0,
           'BD_PR fila 4: profundidades de los 3 estratos de la calicata 102')

        bd = wb['BD_']
        ok(bd['A3'].value == 'CU10410001001', f'BD_!A3 primer código — {bd["A3"].value}')
        ok(bd['F3'].value == 1, 'BD_!F3 estrato 1')
        codigos = [bd[f'A{f}'].value for f in range(3, 9)]
        ok(codigos[:6] == ['CU10410001001', 'CU10410001002', 'CU10410001011',
                           'CU10410001021', 'CU10410001022', 'CU10410001023'],
           f'BD_ códigos correlativos — {codigos}')

        gr = wb['GR_DB']
        ok(gr['F3'].value == 12272.0, 'GR_DB!F3 peso total')
        ok(gr['I3'].value == 100.0, 'GR_DB!I3 primera malla')
        ok(gr['G3'].value == 988.0, 'GR_DB!G3 peso fracción fina')
        ok(gr['AC3'].value == 120.0, 'GR_DB!AC3 N°200 (última malla)')
        ok(isinstance(gr['A3'].value, str) and gr['A3'].value.startswith('='),
           'GR_DB!A3 conserva su fórmula')

        ll = wb['LL_DB']  # límites = 3er ensayo -> fila 5
        ok(ll['F5'].value == 34, 'LL_DB!F5 golpes muestra 1')
        ok(ll['J5'].value == 21.78, 'LL_DB!J5 seco muestra 1')
        ok(ll['K5'].value == 25, 'LL_DB!K5 golpes muestra 2')
        ok(ll['U5'].value == 'R1', 'LL_DB!U5 recipiente LP')

        pr = wb['PR_DE_BD']  # proctor = 2do ensayo -> fila 4
        ok(pr['F4'].value == '101', 'PR_DE_BD!F4 molde')
        ok(pr['G4'].value == 5672.0, 'PR_DE_BD!G4 masa molde m1')
        ok(pr['H4'].value == 10121.0, 'PR_DE_BD!H4 PSHM m1')
        ok(pr['J4'].value == 10122.0, 'PR_DE_BD!J4 PSHM m2')
        ok(isinstance(pr['I4'].value, str) and str(pr['I4'].value).startswith('='),
           'PR_DE_BD!I4 conserva fórmula =+G4')
        ph = wb['PR_HU_BD']
        ok(ph['F4'].value == 'C1' and ph['I4'].value == 111.0, 'PR_HU_BD cápsula 1 fila 4')

        ge = wb['Ge_DB']  # gravedad = 4to ensayo -> fila 6
        ok(ge['E6'].value == 502.0 and ge['H6'].value == 21.0, 'Ge_DB fila 6 muestra 1')
        ok(ge['I6'].value == 500.0, 'Ge_DB fila 6 muestra 2')

        hu = wb['HUM_DB']  # humedad = 5to ensayo -> fila 7
        ok(hu['F7'].value == '22' and hu['I7'].value == 2136.9, 'HUM_DB fila 7 cápsula 1')

        bdens = wb['BD_ENS']
        ok(bdens['H3'].value == 'X', 'BD_ENS!H3 X granulometría')
        ok(bdens['K3'].value == 'X', 'BD_ENS!K3 X proctor (misma calicata)')
        ok(bdens['L5'].value == 'X', 'BD_ENS!L5 X CBR calicata 3')

        res = wb['Res']
        ok(res['C12'].value == 'CU10410001001', f'Res!C12 código activo — {res["C12"].value}')
        ok(res['T3'].value == 'CU10410001011', 'Res!T3 tercer código')

        wb.close()
        print(f"\n{'TODOS LOS CHEQUEOS OK' if not fallos else str(len(fallos)) + ' FALLOS'}")
        return 0 if not fallos else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
