# -*- coding: utf-8 -*-
"""Inspección SOLO LECTURA de la estructura de hojas BD_* y formularios del
maestro MTC original, para diseñar el mapeo de datos del Geoportal.
No modifica ningún archivo: imprime resumen compacto a stdout."""
from openpyxl import load_workbook
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
LIBRO = RAIZ / 'backend' / 'templates' / 'maestro_mtc_original.xlsm'

BD = ['BD_', 'BD_t', 'BD_PR', 'BD_ENS', 'GR_DB', 'LL_DB', 'HUM_DB', 'PR_DE_BD',
      'PR_HU_BD', 'CBR_BD', 'LLs_DB', 'BD_GR', 'BD_LA_2', 'BD_HU_2', 'BD_PR_2',
      'BD_CBR_2', 'Ge_DB', 'Pe_DB', 'BD_MOLDE', 'CBR_CO_M_BD', 'CBR_CO_AI_BD',
      'CBR_CO_DI_BD', 'CBR_CO_EX_BD', 'CBR_CO_PE_BD']
FORM = ['F_GR', 'F_LA', 'F_HU', 'F_PR', 'F_CBR', 'GR_Form22', 'GR_Form2',
        'LLs_Form', 'Cbr_FORM', 'Cbr_FORM2', 'Cbr_A25', 'GePE_Form', 'GePU_FORM',
        'For. Campo', 'For. Campo (2)', 'For. Campo LWD', 'TRAMO', 'Res']

def trunc(val, n=28):
    s = str(val)
    return s[:n] + ('…' if len(s) > n else '')

wb = load_workbook(LIBRO, keep_vba=True, data_only=False, read_only=True)
for nombre in BD:
    if nombre not in wb.sheetnames:
        print(f'== {nombre}: NO EXISTE ==')
        continue
    ws = wb[nombre]
    print(f'== {nombre} dims={ws.calculate_dimension()} ==')
    for i, fila in enumerate(ws.iter_rows(min_row=1, max_row=3, max_col=14, values_only=True), 1):
        print(f'  f{i}: ' + ' | '.join(trunc(v) if v is not None else '·' for v in fila))
for nombre in FORM:
    if nombre not in wb.sheetnames:
        continue
    ws = wb[nombre]
    formulas = []
    for fila in ws.iter_rows(min_row=1, max_row=min(ws.max_row or 1, 60), max_col=min(ws.max_column or 1, 20)):
        for c in fila:
            if isinstance(c.value, str) and c.value.startswith('='):
                formulas.append((c.coordinate, c.value))
    print(f'== {nombre} dims={ws.calculate_dimension()} formulas={len(formulas)} ==')
    for coord, f in formulas[:10]:
        print(f'  {coord}: {trunc(f, 110)}')
wb.close()
