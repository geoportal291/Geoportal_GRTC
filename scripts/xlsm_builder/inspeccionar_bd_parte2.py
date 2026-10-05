# -*- coding: utf-8 -*-
"""Inspección SOLO LECTURA parte 2: TRAMO, Res, datos de F_GR, BD_ completa
y hojas del perfil_original para el mapeo de datos."""
from openpyxl import load_workbook
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]

def trunc(v, n=24):
    s = str(v)
    return s[:n] + ('…' if len(s) > n else '')

def volcar(libro, hojas, filas, cols):
    wb = load_workbook(libro, keep_vba=True, data_only=False, read_only=True)
    for nombre, (r0, r1) in hojas.items():
        if nombre not in wb.sheetnames:
            print(f'== {nombre}: NO EXISTE ==')
            continue
        ws = wb[nombre]
        print(f'== {nombre} dims={ws.calculate_dimension()} ==')
        for i, fila in enumerate(ws.iter_rows(min_row=r0, max_row=r1, max_col=cols, values_only=True),
                                 r0):
            print(f'  f{i}: ' + ' | '.join(trunc(v) if v is not None else '·' for v in fila))
    wb.close()

print('######## MAESTRO MTC ########')
volcar(RAIZ / 'backend' / 'templates' / 'maestro_mtc_original.xlsm',
       {'TRAMO': (1, 5), 'Res': (1, 16), 'BD_': (1, 4), 'F_GR': (7, 22),
        'For. Campo': (1, 5), 'BD_MOLDE': (3, 5)}, 14, 22)

print('######## PERFIL ########')
volcar(RAIZ / 'backend' / 'templates' / 'perfil_original.xlsm',
       {'Registro': (1, 5), 'coordenadas': (1, 5), 'BD_PR': (1, 5), 'cotasT_I': (1, 5),
        'Resumen': (1, 6), 'EVALUACION': (1, 5), 'CONTROL_GENERACION': (1, 5)}, 22, 14)
