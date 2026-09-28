# -*- coding: utf-8 -*-
"""
Informe Excel de Equivalente de Arena (MTC E 114), replicando el estilo
del formato original del laboratorio (hoja EA): lecturas de arcilla y
arena, promedios y EA con fórmulas vivas.

Salida: backend/templates/base/base_equivalente_arena.xlsx
"""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from openpyxl import Workbook
from openpyxl.styles import Border, Font, PatternFill, Side

from comun import (DIR_PLANTILLAS, OSCURO, CALC_FILL, RESULT_FILL,
                   F_LAB, F_TAB_HEAD, F_TAB_CALC, F_RESULT_VAL, F_FIRMA,
                   AL_CENTRO, banda, celda, par_ficha, definir_nombre,
                   hoja_oculta_mapa, hoja_specs_graficos,
                   cabecera_institucional, preparar_hoja)

SALIDA = os.path.join(DIR_PLANTILLAS, "base", "base_equivalente_arena.xlsx")
FMT_CM = "0.00"
FMT_PCT = "0.0"
FMT_FECHA = 'dddd d" de "mmmm" de "yyyy'


def construir():
    wb = Workbook()
    ws = wb.active
    ws.title = "Reporte"
    preparar_hoja(ws, [34] + [13] * 8)  # A + B..I

    mapa = []

    cabecera_institucional(ws, ultima_col=9)
    ws.row_dimensions[7].height = 4

    # franja de código
    fila = 8
    banda(ws, fila, 1, 1, "CÓDIGO", fill=OSCURO)
    ws.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=9)
    for c in range(2, 10):
        celda(ws, fila, c, fill=OSCURO)
    cod = ws.cell(row=fila, column=2)
    cod.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    cod.alignment = AL_CENTRO
    mapa.append(("meta.codigo_ensayo", f"B{fila}", "texto", None))
    ws.row_dimensions[fila].height = 20
    ws.row_dimensions[9].height = 6

    # ficha técnica
    fila = 10
    par_ficha(ws, fila, 1, "PROYECTO", fill_val=RESULT_FILL)
    ws.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=9)
    for c in range(2, 10):
        celda(ws, fila, c, fill=RESULT_FILL)
    mapa.append(("meta.proyecto_nombre", f"B{fila}", "texto", None))

    fila = 11
    par_ficha(ws, fila, 1, "UBICACIÓN")
    par_ficha(ws, fila, 2, "Lugar:")
    par_ficha(ws, fila, 4, "Distrito:")
    par_ficha(ws, fila, 6, "Provincia:")
    par_ficha(ws, fila, 8, "Dpto:")
    mapa += [("meta.tramo_nombre", f"C{fila}", "texto", None),
             ("meta.distrito", f"E{fila}", "texto", None),
             ("meta.provincia", f"G{fila}", "texto", None),
             ("meta.departamento", f"I{fila}", "texto", None)]

    fila = 12
    par_ficha(ws, fila, 1, "SOLICITANTE", ancho_val=3)
    ws.merge_cells(start_row=fila, start_column=5, end_row=fila, end_column=6)
    celda(ws, fila, 5, "Fecha Muestreo:", font=F_LAB, fill="F8FAFC")
    celda(ws, fila, 6, fill="F8FAFC")
    ws.merge_cells(start_row=fila, start_column=7, end_row=fila, end_column=9)
    celda(ws, fila, 7, font=Font(name="Calibri", size=9, bold=True))
    mapa += [("meta.solicitante", f"B{fila}", "texto", None),
             ("meta.fecha_muestreo", f"G{fila}", "fecha", FMT_FECHA)]

    fila = 13
    par_ficha(ws, fila, 1, "COORDENADAS")
    par_ficha(ws, fila, 2, "E:")
    ws.merge_cells(start_row=fila, start_column=3, end_row=fila, end_column=4)
    par_ficha(ws, fila, 4, None)
    par_ficha(ws, fila, 5, "N:")
    ws.merge_cells(start_row=fila, start_column=6, end_row=fila, end_column=7)
    par_ficha(ws, fila, 7, None)
    par_ficha(ws, fila, 8, "Prof. (m):")
    mapa += [("meta.coordenada_este", f"C{fila}", "numero", "0.00"),
             ("meta.coordenada_norte", f"F{fila}", "numero", "0.00"),
             ("meta.profundidad", f"I{fila}", "texto", None)]

    fila = 14
    par_ficha(ws, fila, 1, "DATOS DE MUESTRA")
    par_ficha(ws, fila, 2, "Explor.:")
    par_ficha(ws, fila, 4, "Progresiva:")
    par_ficha(ws, fila, 6, "Estrato:")
    par_ficha(ws, fila, 8, "Lado:")
    mapa += [("meta.calicata", f"C{fila}", "texto", None),
             ("meta.progresiva", f"E{fila}", "texto", None),
             ("meta.estrato", f"G{fila}", "texto", None),
             ("meta.lado", f"I{fila}", "texto", None)]
    for _f in range(10, 15):
        ws.row_dimensions[_f].height = 20
    for _ref in ("C11", "E11", "G11", "I11", "C13", "F13", "I13"):
        ws[_ref].font = Font(name="Calibri", size=9, bold=True)
    ws.row_dimensions[15].height = 6

    # ------------------------------------------------ tabla de lecturas
    fila = 16
    banda(ws, fila, 1, 4, "EQUIVALENTE DE ARENA - MTC E 114")
    f_head = fila + 1
    celda(ws, f_head, 1, "Lectura", font=F_TAB_HEAD, fill=OSCURO)
    for j, nombre in enumerate(["Lectura de la Arcilla (cm)", "Lectura de la Arena (cm)"]):
        celda(ws, f_head, 2 + j, nombre, font=F_TAB_HEAD, fill=OSCURO)
    for c in range(4, 10):
        celda(ws, f_head, c, fill=OSCURO)
    ws.row_dimensions[f_head].height = 16

    f_lec = {}
    for i in range(3):
        f = f_head + 1 + i
        celda(ws, f, 1, f"Lectura {i + 1}")
        for j, campo in enumerate(["arcilla_cm", "arena_cm"]):
            letra = chr(ord("B") + j)
            celda(ws, f, 2 + j, formato=FMT_CM)
            mapa.append((f"datos.tables.lecturas.{i + 1}.{campo}", f"{letra}{f}", "numero", FMT_CM))
        for c in range(4, 10):
            celda(ws, f, c)
        f_lec[i] = f
    f_prim, f_ult = f_lec[0], f_lec[2]

    # promedios (solo lecturas positivas)
    f_prom = f_ult + 1
    celda(ws, f_prom, 1, "Promedio (cm)", font=F_LAB, fill=RESULT_FILL)
    for j in range(2):
        letra = chr(ord("B") + j)
        cel = celda(ws, f_prom, 2 + j, fill=RESULT_FILL)
        cel.font = F_RESULT_VAL
        cel.number_format = FMT_CM
        cel.value = f'=IFERROR(AVERAGEIF({letra}{f_prim}:{letra}{f_ult},">0"),"")'
    for c in range(4, 10):
        celda(ws, f_prom, c, fill=RESULT_FILL)
    f_prom_arc = f_prom
    ws.row_dimensions[f_prom + 1].height = 6

    # ------------------------------------------------ resultado EA
    fila = f_prom + 2
    banda(ws, fila, 1, 9, "RESULTADO")
    fila += 1
    par_ficha(ws, fila, 1, "EQUIVALENTE DE ARENA - EA (%)", fill_val=RESULT_FILL)
    ws.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=9)
    for c in range(2, 10):
        celda(ws, fila, c, fill=RESULT_FILL)
    cel = ws.cell(row=fila, column=2)
    cel.value = (f'=IF(AND(ISNUMBER(B{f_prom_arc}),N(B{f_prom_arc})>0),'
                 f'IFERROR(C{f_prom_arc}/B{f_prom_arc}*100,""),"")')
    cel.font = F_RESULT_VAL
    cel.number_format = FMT_PCT
    cel.alignment = AL_CENTRO
    f_ea = fila
    ws.row_dimensions[fila + 1].height = 6

    # ------------------------------------------------ firmas
    f_firma = f_ea + 4
    bloques = [("ESP. ENSAYOS GEOTECNICOS", 1, 3),
               ("ESP. SUELOS Y PAVIMENTOS", 4, 6),
               ("SUPERVISOR", 7, 9)]
    for _, ci, cf in bloques:
        for c in range(ci, cf + 1):
            ws.cell(row=f_firma, column=c).border = Border(
                top=Side(style="thin", color="0F172A"))
    for texto, ci, cf in bloques:
        ws.merge_cells(start_row=f_firma + 1, start_column=ci, end_row=f_firma + 1, end_column=cf)
        cel = ws.cell(row=f_firma + 1, column=ci, value=texto)
        cel.font = F_FIRMA
        cel.alignment = AL_CENTRO

    ws.print_area = f"A1:I{f_firma + 2}"
    hoja_oculta_mapa(wb, mapa)
    wb.calculation.fullCalcOnLoad = True
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    wb.save(SALIDA)
    print(f"OK -> {SALIDA}  (mapa: {len(mapa)} rutas)")


if __name__ == "__main__":
    construir()
