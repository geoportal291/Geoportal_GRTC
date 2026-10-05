# -*- coding: utf-8 -*-
"""Vuelca los encabezados COMPLETOS (filas 1-2) de todas las hojas BD_* del
maestro MTC original a un archivo de referencia para el mapeo del worker."""
from openpyxl import load_workbook
from pathlib import Path
from openpyxl.utils import get_column_letter

RAIZ = Path(__file__).resolve().parents[2]
LIBRO = RAIZ / 'backend' / 'templates' / 'maestro_mtc_original.xlsm'
SALIDA = Path(__file__).resolve().parent / 'estructura_bd_completa.txt'

HOJAS = ['BD_', 'BD_PR', 'BD_ENS', 'GR_DB', 'LL_DB', 'HUM_DB', 'PR_DE_BD', 'PR_HU_BD',
         'CBR_BD', 'LLs_DB', 'BD_GR', 'BD_LA_2', 'BD_HU_2', 'BD_PR_2', 'BD_CBR_2',
         'Ge_DB', 'Pe_DB', 'CBR_CO_M_BD', 'CBR_CO_AI_BD', 'CBR_CO_DI_BD',
         'CBR_CO_EX_BD', 'CBR_CO_PE_BD', 'For. Campo', 'For. Campo (2)',
         'For. Campo LWD', 'Contenido %w']

wb = load_workbook(LIBRO, keep_vba=True, data_only=False, read_only=True)
lineas = []
for nombre in HOJAS:
    if nombre not in wb.sheetnames:
        lineas.append(f'### {nombre}: NO EXISTE')
        continue
    ws = wb[nombre]
    lineas.append(f'### {nombre} ({ws.calculate_dimension()})')
    for i, fila in enumerate(ws.iter_rows(min_row=1, max_row=2, values_only=True), 1):
        celdas = [f'{get_column_letter(j)}{i}={v!r}' for j, v in enumerate(fila, 1)
                  if v is not None]
        lineas.append(f'  fila{i}: ' + ' ; '.join(celdas) if celdas else f'  fila{i}: (vacía)')
wb.close()
SALIDA.write_text('\n'.join(lineas), encoding='utf-8')
print(f'OK -> {SALIDA} ({len(lineas)} líneas)')
