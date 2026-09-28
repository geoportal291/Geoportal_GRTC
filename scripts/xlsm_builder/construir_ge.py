# -*- coding: utf-8 -*-
"""
Informe Excel de Gravedad Específica de Suelos (MTC E 113), replicando
el orden de campos del formato original del laboratorio (GePU_FORM):
tabla de picnómetro con muestras M-1/M-2, factor de corrección por
temperatura y Ge promedio. Fórmulas vivas para que el laboratorio
pueda seguir trabajando el informe en Excel.

Salida: backend/templates/base/base_gravedad_especifica.xlsx
"""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from openpyxl import Workbook
from openpyxl import Workbook
from openpyxl.styles import Border, Font, PatternFill, Side

from comun import (DIR_PLANTILLAS, OSCURO, CALC_FILL, RESULT_FILL,
                   F_LAB, F_TAB_HEAD, F_TAB_CALC, F_RESULT_VAL, F_FIRMA,
                   AL_CENTRO, banda, celda, par_ficha, definir_nombre,
                   hoja_oculta_mapa, hoja_specs_graficos,
                   cabecera_institucional, preparar_hoja)

SALIDA = os.path.join(DIR_PLANTILLAS, "base", "base_gravedad_especifica.xlsx")
FMT_PESO = "0.00"
FMT_GE = "0.000"
FMT_FECHA = 'dddd d" de "mmmm" de "yyyy'

MUESTRAS = ["m1", "m2"]


def construir():
    wb = Workbook()
    ws = wb.active
    ws.title = "Reporte"
    preparar_hoja(ws, [34] + [13] * 5 + [11, 11, 11])  # A + B..F muestras + G..I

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

    # ficha técnica (idéntica a los demás informes)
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

    # ------------------------------------------------ tabla de picnómetro
    fila = 16
    banda(ws, fila, 1, 6, "GRAVEDAD ESPECÍFICA DE SUELOS - MTC E 113")
    f_head = fila + 1
    celda(ws, f_head, 1, "Parámetro", font=F_TAB_HEAD, fill=OSCURO)
    for j, nombre in enumerate(["M-1", "M-2"]):
        celda(ws, f_head, 2 + j, nombre, font=F_TAB_HEAD, fill=OSCURO)
    ws.row_dimensions[f_head].height = 16

    # (etiqueta, tipo, formato) — mismo orden que el formato original
    params = [
        ("Masa del contenedor (g)", "input", FMT_PESO),
        ("Masa del contenedor + muestra seca (g)", "input", FMT_PESO),
        ("Masa de la muestra seca (g)", "calc", FMT_PESO),
        ("Masa del picnómetro + agua (g)", "input", FMT_PESO),
        ("Masa del picnómetro + agua + muestra (g)", "input", FMT_PESO),
        ("Masa de la muestra sumergida (g)", "calc", FMT_PESO),
        ("Masa del agua desplazada (g)", "calc", FMT_PESO),
        ("Temperatura del agua (°C)", "input", "0.0"),
        ("Factor de corrección por temperatura", "input", "0.0000"),
        ("Gravedad específica (g/cm³)", "calc", FMT_GE),
    ]
    filas = {}
    for i, (etiqueta, tipo, formato) in enumerate(params):
        f = f_head + 1 + i
        celda(ws, f, 1, etiqueta)
        for j in range(2):
            letra = chr(ord("B") + j)
            m = MUESTRAS[j]
            cel = celda(ws, f, 2 + j)
            if tipo == "calc":
                cel.fill = PatternFill("solid", fgColor=CALC_FILL)
                cel.font = F_TAB_CALC
            if formato:
                cel.number_format = formato
            if tipo == "input":
                rutas = {
                    0: f"datos.tables.picnometros.{m}.masa_contenedor",
                    1: f"datos.tables.picnometros.{m}.masa_contenedor_muestra",
                    3: f"datos.tables.picnometros.{m}.masa_picnometro_agua",
                    4: f"datos.tables.picnometros.{m}.masa_picnometro_agua_muestra",
                    7: f"datos.tables.picnometros.{m}.temperatura",
                    8: f"datos.tables.picnometros.{m}.factor_correccion",
                }
                mapa.append((rutas[i], f"{letra}{f}", "texto" if i == 0 else "numero", formato))
        filas[i] = f
    f_mcont, f_mcm = filas[0], filas[1]
    f_msec = filas[2]
    f_mpia, f_mpiam = filas[3], filas[4]
    f_msum, f_mdesp = filas[5], filas[6]
    f_factor = filas[8]
    f_ge = filas[9]
    for j in range(2):
        letra = chr(ord("B") + j)
        ws[f"{letra}{f_msec}"] = (f'=IF(COUNT({letra}{f_mcont}:{letra}{f_mcm})=2,'
                                  f'{letra}{f_mcm}-{letra}{f_mcont},"")')
        ws[f"{letra}{f_msum}"] = (f'=IF(COUNT({letra}{f_mpiam}:{letra}{f_mpia})=2,'
                                  f'{letra}{f_mpiam}-{letra}{f_mpia},"")')
        ws[f"{letra}{f_mdesp}"] = (f'=IF(COUNT({letra}{f_msec},{letra}{f_msum})=2,'
                                   f'{letra}{f_msec}-{letra}{f_msum},"")')
        ws[f"{letra}{f_ge}"] = (f'=IF(AND(ISNUMBER({letra}{f_msec}),N({letra}{f_mdesp})>0),'
                                f'IFERROR({letra}{f_msec}/{letra}{f_mdesp}'
                                f'*IF(N({letra}{f_factor})>0,{letra}{f_factor},1),""),"")')
    ws.row_dimensions[f_ge + 1].height = 6

    # ------------------------------------------------ resultado promedio
    fila = f_ge + 2
    par_ficha(ws, fila, 1, "GRAVEDAD ESPECÍFICA PROMEDIO (g/cm³)", fill_val=RESULT_FILL)
    ws.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=9)
    for c in range(2, 10):
        celda(ws, fila, c, fill=RESULT_FILL)
    cel = ws.cell(row=fila, column=2)
    cel.value = f'=IFERROR(AVERAGE(B{f_ge}:C{f_ge}),"")'
    cel.font = F_RESULT_VAL
    cel.number_format = FMT_GE
    cel.alignment = AL_CENTRO
    f_prom = fila
    ws.row_dimensions[fila + 1].height = 6

    # ------------------------------------------------ firmas
    f_firma = f_prom + 4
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
