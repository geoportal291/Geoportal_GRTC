# -*- coding: utf-8 -*-
"""Verificación COM de recálculo del maestro con datos inyectados.

Abre (ReadOnly, macros deshabilitadas) un maestro generado por
excel_maestro.py, escribe un código de ensayo en Res!C12, fuerza
CalculateFullRebuild y comprueba que las hojas originales calculen
desde las BD: cabeceras de formularios F_* sin #N/A/#REF! y datos
visibles en las BD. No guarda nada.

Uso:
  python verificar_maestro_datos.py --archivo salida.xlsm --codigo CU10410001001
"""
import argparse
import json
import sys
from pathlib import Path

import win32com.client
from pywintypes import com_error

ERRORES = ('#REF!', '#NAME?', '#N/A', '#VALUE!', '#DIV/0!')


def sondear(ws, celdas):
    salida = {}
    for coord in celdas:
        val = ws.Range(coord).Value
        texto = str(val) if val is not None else ''
        salida[coord] = {'valor': val, 'error': any(e in texto for e in ERRORES)}
    return salida


def contar_errores(ws, max_fila=120, max_col=40):
    usada = ws.UsedRange
    filas = min(usada.Rows.Count, max_fila)
    cols = min(usada.Columns.Count, max_col)
    total = 0
    detalle = {}
    for f in range(1, filas + 1):
        for c in range(1, cols + 1):
            val = ws.Cells(f, c).Value
            if isinstance(val, str) and any(e in val for e in ERRORES):
                total += 1
                detalle[f'{ws.Name}!{ws.Cells(f, c).Address(False, False)}'] = val
    return total, detalle


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--archivo', required=True)
    ap.add_argument('--codigo', required=True, help='Código de ensayo de 13 caracteres')
    ap.add_argument('--max-fila', type=int, default=120)
    args = ap.parse_args()

    ruta = Path(args.archivo).resolve()
    if not ruta.is_file():
        print(json.dumps({'ok': False, 'error': f'No existe {ruta}'}))
        sys.exit(2)

    excel = win32com.client.DispatchEx('Excel.Application')
    excel.Visible = False
    excel.DisplayAlerts = False
    excel.EnableEvents = False
    excel.AutomationSecurity = 3
    resultado = {'ok': True, 'checks': {}, 'errores': {}}
    try:
        wb = excel.Workbooks.Open(str(ruta), UpdateLinks=0, ReadOnly=True,
                                  IgnoreReadOnlyRecommended=True, AddToMru=False)
        try:
            res = wb.Worksheets('Res')
            res.Range('C12').Value = args.codigo
            excel.CalculateFullRebuild()

            # 1) Cabecera del panel Res calcula desde TRAMO/BD_PR
            checks = sondear(res, ['C2', 'C7', 'F7', 'G7'])
            resultado['checks']['Res'] = checks

            # 2) Formularios F_* calculan cabeceras desde BD_PR/GR_DB
            for nombre, celdas in [('F_GR', ['C3', 'C5', 'C6', 'C8', 'D13']),
                                   ('F_LA', ['B2', 'B3', 'B5', 'B6']),
                                   ('F_PR', ['C3', 'C5', 'C6']),
                                   ('F_HU', ['B2', 'B3', 'B5'])]:
                if nombre in [s.Name for s in wb.Worksheets]:
                    resultado['checks'][nombre] = sondear(wb.Worksheets(nombre), celdas)

            # 3) Errores de fórmula en hojas clave
            for nombre in ['Res', 'F_GR', 'F_LA', 'F_HU', 'F_PR', 'F_CBR',
                           'BD_', 'BD_PR', 'BD_ENS', 'GR_DB', 'LL_DB', 'HUM_DB',
                           'PR_DE_BD', 'PR_HU_BD']:
                if nombre in [s.Name for s in wb.Worksheets]:
                    total, detalle = contar_errores(wb.Worksheets(nombre), args.max_fila)
                    if total:
                        resultado['errores'].update(detalle)
            resultado['ok'] = not resultado['errores'] and all(
                not c.get('error') for checks in resultado['checks'].values()
                for c in checks.values())
        finally:
            wb.Close(False)
    except com_error as exc:
        resultado = {'ok': False, 'error': str(exc)}
    finally:
        excel.Quit()

    print(json.dumps(resultado, ensure_ascii=False, default=str))
    sys.exit(0 if resultado['ok'] else 1)


if __name__ == '__main__':
    main()
