# -*- coding: utf-8 -*-
"""
Construye la plantilla base (xlsx, pre-VBA) del Informe Excel de
Proctor Modificado (MTC E 115) — mismo estilo que el informe PDF.

Salida: backend/templates/base/base_proctor.xlsx
"""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from openpyxl import Workbook
from openpyxl.chart import ScatterChart, Reference, Series
from openpyxl.chart.marker import Marker
from openpyxl.chart.axis import ChartLines
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Border, Font, PatternFill, Side

from comun import (DIR_PLANTILLAS, OSCURO, CALC_FILL, RESULT_FILL,
                   F_LAB, F_TAB_HEAD, F_TAB_CALC, F_RESULT_VAL, F_FIRMA,
                   AL_CENTRO, banda, celda, par_ficha, definir_nombre,
                   hoja_oculta_mapa, hoja_specs_graficos,
                   cabecera_institucional, preparar_hoja)

SALIDA = os.path.join(DIR_PLANTILLAS, "base", "base_proctor.xlsx")
FMT_PESO = "0.00"
FMT_DENS = "0.000"
FMT_FECHA = 'dddd d" de "mmmm" de "yyyy'

MUESTRAS = ["M1", "M2", "M3", "M4"]


def construir():
    wb = Workbook()
    ws = wb.active
    ws.title = "Reporte"
    preparar_hoja(ws, [34] + [11] * 8)

    mapa = []

    # ------------------------------------- cabecera, código y ficha técnica
    cabecera_institucional(ws, ultima_col=9)
    ws.row_dimensions[7].height = 4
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
    par_ficha(ws, fila, 5, "N:")
    ws.merge_cells(start_row=fila, start_column=6, end_row=fila, end_column=7)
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
    for _f in range(10, 15):            # ficha técnica compacta y pareja
        ws.row_dimensions[_f].height = 20
    # valores de ubicación/coordenadas a 9pt: sin saltos de línea que
    # descuadren la ficha ("La Convención", "0.00 - 0.20 m")
    for _ref in ("C11", "E11", "G11", "I11", "C13", "F13", "I13"):
        ws[_ref].font = Font(name="Calibri", size=9, bold=True)
    ws.row_dimensions[15].height = 6

    # ---------------------------------------------- equipo y compactación
    fila = 16
    banda(ws, fila, 1, 9, "COMPACTACIÓN PROCTOR MODIFICADO - MTC E 115")
    fila = 17
    par_ficha(ws, fila, 1, "EQUIPO / MOLDE")
    par_ficha(ws, fila, 2, "Código:")
    par_ficha(ws, fila, 4, "Diám. (cm):")
    par_ficha(ws, fila, 6, "Altura (cm):")
    par_ficha(ws, fila, 8, "Vol. (cm³):")
    ws[f"I{fila}"] = '=IF(AND(ISNUMBER(E17),E17>0,ISNUMBER(G17),G17>0),ROUND(PI()*POWER(E17,2)*G17/4,1),"")'
    ws[f"I{fila}"].fill = PatternFill("solid", fgColor=CALC_FILL)
    ws[f"I{fila}"].font = F_TAB_CALC
    mapa += [
        ("datos.general_fields.codigo_molde", f"C{fila}", "texto", None),
        ("datos.general_fields.diametro_cm", f"E{fila}", "numero", FMT_PESO),
        ("datos.general_fields.altura_cm", f"G{fila}", "numero", FMT_PESO),
    ]
    fila = 18
    par_ficha(ws, fila, 1, "COMPACTACIÓN")
    par_ficha(ws, fila, 2, "Golpes/capa:")
    par_ficha(ws, fila, 4, "N° capas:")
    par_ficha(ws, fila, 6, "Martillo (lb):", ancho_val=3)
    mapa += [
        ("datos.general_fields.golpes_por_capa", f"C{fila}", "numero", "0"),
        ("datos.general_fields.numero_capas", f"E{fila}", "numero", "0"),
        ("datos.general_fields.masa_martillo_lb", f"G{fila}", "numero", "0"),
    ]
    ws.row_dimensions[19].height = 6

    # ----------------------------------------------- tabla datos de ensayo
    # cada muestra ocupa un par de columnas para llegar al ancho A..I
    PARES = [(2, 3), (4, 5), (6, 7), (8, 9)]   # B:C, D:E, F:G, H:I
    LETRAS = ["B", "D", "F", "H"]               # celda ancla del valor

    def tabla_dos(ws, fila_h, titulo, params, calc_fill=True):
        banda(ws, fila_h - 1, 1, 9, titulo)
        celda(ws, fila_h, 1, "Parámetro", font=F_TAB_HEAD, fill=OSCURO)
        for j, (c1, c2) in enumerate(PARES):
            ws.merge_cells(start_row=fila_h, start_column=c1, end_row=fila_h, end_column=c2)
            celda(ws, fila_h, c1, MUESTRAS[j], font=F_TAB_HEAD, fill=OSCURO)
            celda(ws, fila_h, c2, fill=OSCURO)
        ws.row_dimensions[fila_h].height = 16
        filas = {}
        for i, (etiqueta, es_calc, formato) in enumerate(params):
            f = fila_h + 1 + i
            celda(ws, f, 1, etiqueta)
            for (c1, c2) in PARES:
                ws.merge_cells(start_row=f, start_column=c1, end_row=f, end_column=c2)
                cel = celda(ws, f, c1)
                celda(ws, f, c2)
                if es_calc and calc_fill:
                    cel.fill = PatternFill("solid", fgColor=CALC_FILL)
                    ws.cell(row=f, column=c2).fill = PatternFill("solid", fgColor=CALC_FILL)
                    cel.font = F_TAB_CALC
                if formato:
                    cel.number_format = formato
            filas[i] = f
        return filas

    f_datos = tabla_dos(ws, 21, "DATOS DE ENSAYO", [
        ("Masa del molde (g)", False, FMT_PESO),
        ("Masa molde + suelo húmedo (g)", False, FMT_PESO),
        ("Agua incrementada (g)", False, FMT_PESO),
        ("Masa del suelo húmedo (g)", True, FMT_PESO),
        ("Volumen del molde (cm³)", True, FMT_PESO),
        ("Densidad húmeda (g/cm³)", True, FMT_DENS),
    ])
    f_molde, f_molde_suelo, f_agua_inc = f_datos[0], f_datos[1], f_datos[2]
    f_suelo_hum, f_vol, f_dens_hum = f_datos[3], f_datos[4], f_datos[5]
    for j, col in enumerate(LETRAS):
        n = j + 1
        mapa += [
            (f"datos.tables.datos_ensayo.m{n}.masa_molde", f"{col}{f_molde}", "numero", FMT_PESO),
            (f"datos.tables.datos_ensayo.m{n}.masa_suelo_humedo_molde", f"{col}{f_molde_suelo}", "numero", FMT_PESO),
            (f"datos.tables.datos_ensayo.m{n}.agua_incrementada", f"{col}{f_agua_inc}", "numero", FMT_PESO),
        ]
        ws[f"{col}{f_suelo_hum}"] = (f'=IF(AND(ISNUMBER({col}{f_molde}),{col}{f_molde}>=0,'
                                    f'ISNUMBER({col}{f_molde_suelo}),{col}{f_molde_suelo}>{col}{f_molde}),'
                                    f'{col}{f_molde_suelo}-{col}{f_molde},"")')
        # El volumen sólo procede de las dimensiones reales del molde.
        # Un valor por defecto inventaría densidades y MDS/OCH.
        ws[f"{col}{f_vol}"] = '=IF(AND(ISNUMBER($I$17),$I$17>0),$I$17,"")'
        ws[f"{col}{f_dens_hum}"] = (f'=IF(AND(ISNUMBER({col}{f_suelo_hum}),{col}{f_suelo_hum}>0,'
                                    f'ISNUMBER({col}{f_vol}),{col}{f_vol}>0),'
                                    f'{col}{f_suelo_hum}/{col}{f_vol},"")')
    ws.row_dimensions[f_datos[5] + 1].height = 6

    # ------------------------------------------ tabla cálculo de la humedad
    f_hum_tbl = f_dens_hum + 3
    f_h = tabla_dos(ws, f_hum_tbl + 1, "CÁLCULO DE LA HUMEDAD", [
        ("Cápsula N°", False, None),
        ("Masa de cápsula (g)", False, FMT_PESO),
        ("Masa cápsula + suelo húmedo (g)", False, FMT_PESO),
        ("Masa cápsula + suelo seco (g)", False, FMT_PESO),
        ("Masa de agua (g)", True, FMT_PESO),
        ("Masa de suelo seco (g)", True, FMT_PESO),
        ("Contenido de humedad (%)", True, FMT_PESO),
        ("Densidad seca (g/cm³)", True, FMT_DENS),
    ])
    f_caps, f_mcap = f_h[0], f_h[1]
    f_mcap_hum, f_mcap_sec = f_h[2], f_h[3]
    f_magua, f_msec, f_humedad, f_dens_sec = f_h[4], f_h[5], f_h[6], f_h[7]
    for j, col in enumerate(LETRAS):
        n = j + 1
        mapa += [
            (f"datos.tables.calculo_humedad.m{n}.capsula_nro", f"{col}{f_caps}", "texto", None),
            (f"datos.tables.calculo_humedad.m{n}.masa_capsula", f"{col}{f_mcap}", "numero", FMT_PESO),
            (f"datos.tables.calculo_humedad.m{n}.masa_capsula_suelo_humedo", f"{col}{f_mcap_hum}", "numero", FMT_PESO),
            (f"datos.tables.calculo_humedad.m{n}.masa_capsula_suelo_seco", f"{col}{f_mcap_sec}", "numero", FMT_PESO),
        ]
        ws[f"{col}{f_magua}"] = (f'=IF(AND(ISNUMBER({col}{f_mcap_hum}),ISNUMBER({col}{f_mcap_sec}),'
                                 f'{col}{f_mcap_hum}>={col}{f_mcap_sec}),'
                                 f'{col}{f_mcap_hum}-{col}{f_mcap_sec},"")')
        ws[f"{col}{f_msec}"] = (f'=IF(AND(ISNUMBER({col}{f_mcap}),{col}{f_mcap}>=0,'
                                f'ISNUMBER({col}{f_mcap_sec}),{col}{f_mcap_sec}>{col}{f_mcap}),'
                                f'{col}{f_mcap_sec}-{col}{f_mcap},"")')
        ws[f"{col}{f_humedad}"] = (f'=IF(AND(ISNUMBER({col}{f_magua}),{col}{f_magua}>=0,'
                                   f'ISNUMBER({col}{f_msec}),{col}{f_msec}>0),'
                                   f'{col}{f_magua}/{col}{f_msec}*100,"")')
        ws[f"{col}{f_dens_sec}"] = (f'=IF(AND(ISNUMBER({col}{f_humedad}),{col}{f_humedad}>=0,'
                                    f'ISNUMBER({col}{f_dens_hum}),{col}{f_dens_hum}>0),'
                                    f'{col}{f_dens_hum}/(1+{col}{f_humedad}/100),"")')

    # ------------------------------------------------------- resultados MDS/OCH
    f_mds = f_dens_sec + 2
    par_ficha(ws, f_mds, 1, "MÁXIMA DENSIDAD SECA (g/cm³)", fill_val=RESULT_FILL)
    ws.merge_cells(start_row=f_mds, start_column=2, end_row=f_mds, end_column=9)
    for c in range(2, 10):
        celda(ws, f_mds, c, fill=RESULT_FILL)
    cel = ws.cell(row=f_mds, column=2)
    cel.value = "=IF(ISNUMBER(_DATOS!$F$5),_DATOS!$F$5,\"\")"
    cel.font = F_RESULT_VAL
    cel.number_format = '0.000" g/cm³"'
    cel.alignment = AL_CENTRO

    f_och = f_mds + 1
    par_ficha(ws, f_och, 1, "HUMEDAD ÓPTIMA (%)", fill_val=RESULT_FILL)
    ws.merge_cells(start_row=f_och, start_column=2, end_row=f_och, end_column=9)
    for c in range(2, 10):
        celda(ws, f_och, c, fill=RESULT_FILL)
    cel = ws.cell(row=f_och, column=2)
    cel.value = "=IF(ISNUMBER(_DATOS!$F$4),_DATOS!$F$4,\"\")"
    cel.font = F_RESULT_VAL
    cel.number_format = '0.00" %"'
    cel.alignment = AL_CENTRO
    ws.row_dimensions[f_och + 1].height = 6

    # ------------------------------------- procedimiento según gradación
    # Réplica con fórmulas vivas de proctorABC.js (MTC E 115 §§2.2/2.3):
    # sin datos muestra la falta de información, nunca asume un método.
    f_proc = f_och + 2
    banda(ws, f_proc, 1, 9, "PROCEDIMIENTO SEGÚN GRADACIÓN - MTC E 115 (2.2 / 2.3)")
    r1 = f_proc + 1
    par_ficha(ws, r1, 1, "Ret. acum. Nº 4 (%):")
    par_ficha(ws, r1, 4, "Ret. acum. 3/8\" (%):")
    par_ficha(ws, r1, 7, "Ret. acum. 3/4\" (%):")
    # La etiqueta de 3/4 ocupa G; H queda libre para leerla y el dato va
    # en I. El mapa nunca puede escribir sobre el rótulo institucional.
    mapa += [
        ("datos.general_fields.retenido_n4", f"C{r1}", "numero", "0.00"),
        ("datos.general_fields.retenido_3_8", f"E{r1}", "numero", "0.00"),
        ("datos.general_fields.retenido_3_4", f"I{r1}", "numero", "0.00"),
    ]
    r2 = r1 + 1
    par_ficha(ws, r2, 1, "Método especificado:")
    par_ficha(ws, r2, 4, "Método aplicado:")
    par_ficha(ws, r2, 7, "N° capas:")
    mapa.append(("datos.general_fields.metodo_especificado", f"C{r2}", "texto", None))
    r3 = r2 + 1
    par_ficha(ws, r3, 1, "Golpes/capa:")
    par_ficha(ws, r3, 4, "Diám. nominal (mm):")
    par_ficha(ws, r3, 7, "Tamiz de preparación (mm):")
    # AUTOMATICO debe estar GUARDADO explícitamente, no inferirse ante C46
    # vacío. Construir los IF en Python reduce errores de anidamiento.
    ws[f"K{r2}"] = f'=UPPER(TRIM(C{r2}))'
    advertencia_auto = "Método recomendado por gradación; prevalece la especificación del material."
    advertencia_manual = "Método especificado compatible con la gradación."
    auto = f'OR(K{r2}="AUTOMATICO",K{r2}="AUTOMÁTICO")'
    validacion_gradacion = [
        (f'COUNT(C{r1},E{r1},I{r1})<>3',
         "Se requieren retenidos válidos en Nº 4, 3/8 y 3/4."),
        (f'OR(MIN(C{r1},E{r1},I{r1})<0,MAX(C{r1},E{r1},I{r1})>100)',
         "Los retenidos deben estar entre 0 y 100%."),
        (f'OR(I{r1}>E{r1},E{r1}>C{r1})',
         "Los retenidos acumulados no son coherentes con el orden de los tamices."),
        (f'I{r1}>30',
         "Fuera del alcance de MTC E 115: retenido en 3/4 superior al 30%."),
        (f'I{r1}=30',
         "Retenido 3/4 igual a 30%: revisar la especificación antes de asignar el método."),
        (f'K{r2}=""',
         "Se requiere método especificado A, B, C o Automatico guardado en el ensayo."),
        (f'AND(K{r2}<>"A",K{r2}<>"B",K{r2}<>"C",NOT({auto}))',
         "Método especificado no reconocido; conserve y revise el dato original."),
        (f'OR(AND(K{r2}="A",C{r1}>20),AND(K{r2}="B",E{r1}>20))',
         "El método especificado no cumple la gradación requerida por MTC E 115."),
    ]
    grado = f'IF({auto},"{advertencia_auto}","{advertencia_manual}")'
    for condicion, mensaje in reversed(validacion_gradacion):
        grado = f'IF({condicion},"{mensaje}",{grado})'
    ws[f"L{r2}"] = "=" + grado
    ws[f"M{r2}"] = (f'=IF(OR(L{r2}="Método recomendado por gradación; prevalece la '
                    f'especificación del material.",L{r2}="Método especificado compatible '
                    f'con la gradación."),'
                    f'IF({auto},'
                    f'IF(C{r1}<=20,"A",IF(E{r1}<=20,"B","C")),K{r2}),"")')
    ws[f"E{r2}"] = f"=M{r2}"
    ws[f"I{r2}"] = f'=IF(M{r2}="","",5)'
    ws[f"C{r3}"] = f'=IF(M{r2}="","",IF(M{r2}="C",56,25))'
    ws[f"E{r3}"] = f'=IF(M{r2}="","",IF(M{r2}="C",152.4,101.6))'
    ws[f"I{r3}"] = f'=IF(M{r2}="","",IF(M{r2}="A",4.75,IF(M{r2}="B",9.5,19)))'
    for celda_calc in (f"E{r2}", f"I{r2}", f"C{r3}", f"E{r3}", f"I{r3}"):
        ws[celda_calc].fill = PatternFill("solid", fgColor=CALC_FILL)
        ws[celda_calc].font = F_TAB_CALC
        ws[celda_calc].alignment = AL_CENTRO
    ws[f"E{r3}"].number_format = "0.0"
    ws[f"I{r3}"].number_format = "0.00"
    ws[f"I{r2}"].number_format = "0"
    ws[f"C{r3}"].number_format = "0"

    # Verificación física que no depende de valores nominales supuestos.
    # El margen de 5 % en diámetro y 0.25 lb en martillo sigue el contrato
    # de proctor_abc_maestro.py; el volumen se calcula con diámetro REAL.
    equipo = (
        f'AND(ISNUMBER($E$17),$E$17>0,ISNUMBER($G$17),$G$17>0,'
        f'ISNUMBER($I$17),$I$17>0,ABS($E$17-E{r3}/10)<=E{r3}/10*0.05,'
        f'ISNUMBER($C$18),$C$18=C{r3},ISNUMBER($E$18),$E$18=I{r2},'
        f'ISNUMBER($G$18),ABS($G$18-10)<=0.25)'
    )
    ws[f"N{r2}"] = (f'=IF(M{r2}="","",IF({equipo},"",'
                     '"Falta equipo real o golpes, capas, martillo y molde no corresponden al método."))')
    # Cuatro pares con cápsula identificada, masas coherentes y humedad
    # medible; diferencias >=1e-5 previenen puntos duplicados para LINEST.
    medidas = []
    for col in LETRAS:
        medidas.append(
            f'AND(LEN(TRIM({col}{f_caps}&""))>0,'
            f'ISNUMBER({col}{f_molde}),{col}{f_molde}>=0,'
            f'ISNUMBER({col}{f_molde_suelo}),{col}{f_molde_suelo}>{col}{f_molde},'
            f'ISNUMBER({col}{f_mcap}),{col}{f_mcap}>=0,'
            f'ISNUMBER({col}{f_mcap_hum}),ISNUMBER({col}{f_mcap_sec}),'
            f'{col}{f_mcap_hum}>={col}{f_mcap_sec},{col}{f_mcap_sec}>{col}{f_mcap},'
            f'ISNUMBER({col}{f_humedad}),{col}{f_humedad}>=0,'
            f'ISNUMBER({col}{f_dens_sec}),{col}{f_dens_sec}>0)'
        )
    for j, col in enumerate(LETRAS):
        for other in LETRAS[j + 1:]:
            medidas.append(f'ABS({col}{f_humedad}-{other}{f_humedad})>=0.00001')
    muestras_validas = 'AND(' + ','.join(medidas) + ')'
    ws[f"O{r2}"] = (f'=IF(M{r2}="","",IF({muestras_validas},"",'
                     '"Se requieren cuatro probetas físicas completas con humedades distintas."))')
    # P46 es la única señal que habilita el ajuste, nunca se rellena a mano.
    ws[f"P{r2}"] = f'=IF(AND(M{r2}<>"",N{r2}="",O{r2}=""),1,0)'
    f_aviso = r3 + 1
    ws.merge_cells(start_row=f_aviso, start_column=2, end_row=f_aviso, end_column=9)
    ws[f"B{f_aviso}"] = (
        f'=IF(M{r2}="",L{r2},IF(N{r2}<>"",N{r2},IF(O{r2}<>"",O{r2},'
        f'IF(_DATOS!$G$4<>1,"La curva no tiene un máximo interior confiable '
        f'entre las humedades medidas.",L{r2}))))'
    )
    ws[f"B{f_aviso}"].font = Font(name="Calibri", size=8, italic=True)
    for col_oculta in ("K", "L", "M", "N", "O", "P"):
        ws.column_dimensions[col_oculta].hidden = True
    ws.row_dimensions[f_aviso + 1].height = 6

    # ---------------------------------------------------------------- gráfico
    f_graf = f_aviso + 2
    from openpyxl.worksheet.pagebreak import Break
    ws.row_breaks.append(Break(id=f_graf - 1))
    banda(ws, f_graf, 1, 9, "CURVA DE COMPACTACIÓN")

    hd = wb.create_sheet("_DATOS")
    hd.sheet_state = "hidden"
    # puntos de ensayo (x = humedad, y = densidad seca)
    for j, col in enumerate(LETRAS):
        r = 3 + j
        hd[f"A{r}"] = (f'=IF(OR(Reporte!$P${r2}<>1,'
                       f'NOT(ISNUMBER(Reporte!{col}{f_humedad})),'
                       f'NOT(ISNUMBER(Reporte!{col}{f_dens_sec})),'
                       f'Reporte!{col}{f_humedad}<0,Reporte!{col}{f_dens_sec}<=0),'
                       f'NA(),Reporte!{col}{f_humedad})')
        hd[f"B{r}"] = (f"=IF(ISNA(A{r}),NA(),Reporte!{col}{f_dens_sec})")
    # Contrato PROVISIONAL: exactamente cuatro probetas y polinomio cúbico
    # LINEST. No se extrapola desde menos muestras ni se usa una parábola.
    # Con cuatro puntos LINEST es interpolación cúbica exacta.
    for cel, indice in (("F1", 1), ("F2", 2), ("F3", 3), ("G1", 4)):
        hd[cel] = (f'=IF(Reporte!$P${r2}<>1,"",'
                   f'IFERROR(INDEX(LINEST(B3:B6,A3:A6^{{1,2,3}}),1,{indice}),""))')
    # 201 muestras del 5 % antes del mínimo al 5 % después del máximo.
    hd["G2"] = '=IF(COUNT(A3:A6)<>4,"",MIN(A3:A6)-0.05*(MAX(A3:A6)-MIN(A3:A6)))'
    hd["G3"] = '=IF(NOT(ISNUMBER(G2)),"",((MAX(A3:A6)+0.05*(MAX(A3:A6)-MIN(A3:A6)))-G2)/200)'
    for i in range(201):
        r = 3 + i
        hd[f"H{r}"] = '=IF(OR(COUNT($A$3:$A$6)<>4,NOT(ISNUMBER($G$2))),"",$G$2+(ROW()-3)*$G$3)'
        hd[f"I{r}"] = (f'=IF(OR(NOT(ISNUMBER(H{r})),COUNT($F$1:$F$3,$G$1)<>4),'
                        f'"",$F$1*H{r}^3+$F$2*H{r}^2+$F$3*H{r}+$G$1)')
    # MATCH usa el primer máximo de la grilla, como el cálculo JS.
    # Se publica sólo si está ESTRICTAMENTE dentro de la grilla y del
    # intervalo real medido; no sirve un máximo extrapolado ni en el borde.
    hd["F6"] = '=IF(COUNT($I$3:$I$203)<>201,"",IFERROR(MATCH(MAX($I$3:$I$203),$I$3:$I$203,0),""))'
    hd["F7"] = '=IF(ISNUMBER(F6),INDEX($H$3:$H$203,F6),"")'
    hd["G4"] = (
        f'=IFERROR(IF(AND(Reporte!$P${r2}=1,ISNUMBER($F$6),$F$6>1,$F$6<201,'
        '$F$7>MIN($A$3:$A$6),$F$7<MAX($A$3:$A$6),'
        'INDEX($I$3:$I$203,$F$6)>0),1,0),0)'
    )
    hd["F4"] = '=IF($G$4=1,$F$7,"")'  # OCH (%)
    hd["F5"] = '=IF($G$4=1,INDEX($I$3:$I$203,$F$6),"")'  # MDS (g/cm³)
    hd["K3"] = "=IF(ISNUMBER($F$4),$F$4,NA())"
    hd["L3"] = "=IF(ISNUMBER($F$5),$F$5,NA())"
    for nombre, ref in {"CurvaX": "$A$3:$A$6", "CurvaY": "$B$3:$B$6",
                        "AjusteX": "$H$3:$H$203", "AjusteY": "$I$3:$I$203",
                        "MDSX": "$K$3", "MDSY": "$L$3"}.items():
        definir_nombre(wb, nombre, "_DATOS", ref)

    ch = ScatterChart()
    ch.title = "Curva de Compactación — Densidad Seca (g/cm³) vs Humedad (%)"
    ch.height = 12.6
    ch.width = 16.4
    ch.x_axis.majorGridlines = ChartLines()
    ch.y_axis.majorGridlines = ChartLines()
    ch.legend.position = "b"
    ch.legend.overlay = False
    ch.varyColors = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False

    def serie(chart, x_ref, y_ref, titulo, color, linea=False, suave=False,
              marker=False, size=7):
        xv = Reference(hd, range_string=f"_DATOS!{x_ref}")
        yv = Reference(hd, range_string=f"_DATOS!{y_ref}")
        s = Series(yv, xv, title=titulo)
        if linea or suave:
            s.graphicalProperties.line = LineProperties(solidFill=color, w=24000)
        else:
            s.graphicalProperties.line = LineProperties(noFill=True)
        if marker:
            s.marker = Marker(symbol="circle", size=size)
            s.marker.graphicalProperties.solidFill = color
            s.marker.graphicalProperties.line = LineProperties(solidFill=color)
        else:
            s.marker = Marker(symbol="none")
        s.smooth = bool(suave)
        chart.series.append(s)

    serie(ch, "$H$3:$H$203", "$I$3:$I$203", "Ajuste MTC (Cúbico)", "DC2626", suave=True)
    serie(ch, "$A$3:$A$6", "$B$3:$B$6", "Puntos de Ensayo", "1E40AF", marker=True, size=8)
    serie(ch, "$K$3:$K$3", "$L$3:$L$3", "Máxima Densidad Seca", "059669", marker=True, size=10)
    ws.add_chart(ch, f"A{f_graf + 1}")

    RG = "'_DATOS'!"
    series_specs = [
        ("curva_compactacion", "Curva de Compactación Proctor Modificado",
         "xy", f"A{f_graf + 1}", 620, 480, "NO", "", "", "", "",
         "Contenido de Humedad (%)", "Densidad Seca (g/cm³)",
         "Ajuste MTC (Cúbico)", "linea_suave", f"{RG}$H$3:$H$203", f"{RG}$I$3:$I$203", "DC2626", 1),
        ("curva_compactacion", "", "", "", "", "", "", "", "", "", "", "", "",
         "Puntos de Ensayo", "marcador", f"{RG}$A$3:$A$6", f"{RG}$B$3:$B$6", "1E40AF", 2),
        ("curva_compactacion", "", "", "", "", "", "", "", "", "", "", "", "",
         "Máxima Densidad Seca", "marcador", f"{RG}$K$3:$K$3", f"{RG}$L$3:$L$3", "059669", 3),
    ]
    hoja_specs_graficos(wb, series_specs)

    # ---------------------------------------------------------------- firmas
    f_firma = f_graf + 31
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
    print(f"OK -> {SALIDA}  (filas: hasta {f_firma + 2}, mapa: {len(mapa)} rutas)")


if __name__ == "__main__":
    construir()
