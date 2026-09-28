# -*- coding: utf-8 -*-
"""
Informe Excel de Abrasión de los Ángeles (MTC E 207), replicando el
estilo del formato original del laboratorio (hoja 'Abrasión'):
gradación, revoluciones, billas, pesadas y % de desgaste con fórmula
viva.

Salida: backend/templates/base/base_abrasion.xlsx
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

SALIDA = os.path.join(DIR_PLANTILLAS, "base", "base_abrasion.xlsx")
FMT_PESO = "0.0"
FMT_PCT = "0.00"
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

    # ------------------------------------------------ datos de la máquina
    fila = 16
    banda(ws, fila, 1, 9, "RESISTENCIA A LA ABRASIÓN - ENSAYO DE LOS ÁNGELES (MTC E 207)")
    fila = 17
    par_ficha(ws, fila, 1, "Tamaño máximo / Gradación:")
    ws.merge_cells(start_row=fila, start_column=3, end_row=fila, end_column=4)
    celda(ws, fila, 3, fill=RESULT_FILL)
    par_ficha(ws, fila, 5, "N° de revoluciones:")
    celda(ws, fila, 7, fill=RESULT_FILL)
    par_ficha(ws, fila, 8, "N° de billas:")
    celda(ws, fila, 9, fill=RESULT_FILL)
    mapa += [("datos.general_fields.gradacion", f"C{fila}", "texto", None),
             ("datos.general_fields.n_revoluteras", f"G{fila}", "numero", "0"),
             ("datos.general_fields.n_billas", f"I{fila}", "numero", "0")]
    f_grad = fila
    ws.row_dimensions[fila + 1].height = 6

    # ------------------------------------------------ pesadas y desgaste
    fila = f_grad + 2
    banda(ws, fila, 1, 4, "PESADAS")
    f_head = fila + 1
    celda(ws, f_head, 1, "Parámetro", font=F_TAB_HEAD, fill=OSCURO)
    celda(ws, f_head, 2, "Muestra", font=F_TAB_HEAD, fill=OSCURO)
    for c in range(3, 10):
        celda(ws, f_head, c, fill=OSCURO)
    ws.row_dimensions[f_head].height = 16

    params = [
        ("Peso Inicial (g)", "input", FMT_PESO),
        ("Peso Final (g)", "input", FMT_PESO),
        ("Pérdida de masa (g)", "calc", FMT_PESO),
        ("% de Desgaste", "calc", FMT_PCT),
    ]
    filas = {}
    for i, (etiqueta, tipo, formato) in enumerate(params):
        f = f_head + 1 + i
        celda(ws, f, 1, etiqueta)
        cel = celda(ws, f, 2)
        if tipo == "calc":
            cel.fill = PatternFill("solid", fgColor=CALC_FILL)
            cel.font = F_TAB_CALC
        if formato:
            cel.number_format = formato
        for c in range(3, 10):
            celda(ws, f, c)
        if tipo == "input":
            ruta = ("datos.tables.abrasion.muestra.peso_inicial"
                    if i == 0 else "datos.tables.abrasion.muestra.peso_final")
            mapa.append((ruta, f"B{f}", "numero", formato))
        filas[i] = f
    f_pi, f_pf, f_perd, f_desg = filas[0], filas[1], filas[2], filas[3]
    ws[f"B{f_perd}"] = f'=IF(COUNT(B{f_pi}:B{f_pf})=2,B{f_pi}-B{f_pf},"")'
    ws[f"B{f_desg}"] = (f'=IF(AND(ISNUMBER(B{f_perd}),N(B{f_pi})>0),'
                        f'IFERROR(B{f_perd}/B{f_pi}*100,0),"")')
    ws.row_dimensions[f_desg + 1].height = 6

    # ------------------------------------------------ resultado destacado
    fila = f_desg + 2
    par_ficha(ws, fila, 1, "% DE DESGASTE (ABRASIÓN)", fill_val=RESULT_FILL)
    ws.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=9)
    for c in range(2, 10):
        celda(ws, fila, c, fill=RESULT_FILL)
    cel = ws.cell(row=fila, column=2)
    cel.value = f'=IF(ISNUMBER(B{f_desg}),B{f_desg},"")'
    cel.font = F_RESULT_VAL
    cel.number_format = FMT_PCT
    cel.alignment = AL_CENTRO
    f_res = fila
    ws.row_dimensions[fila + 1].height = 6

    # ------------------------------------------------ firmas
    f_firma = f_res + 4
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
