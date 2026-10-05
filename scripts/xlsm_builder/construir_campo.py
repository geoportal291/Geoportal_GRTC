# -*- coding: utf-8 -*-
"""Informes de campo con fórmulas vivas; reutiliza el VBA institucional existente.

No requiere Excel/COM ni cambia las opciones de seguridad del usuario.
Los originales del laboratorio no se modifican.
"""
import os
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font
from comun import (DIR_PLANTILLAS, OSCURO, RESULT_FILL, CALC_FILL,
                   banda, celda, hoja_oculta_mapa, cabecera_institucional,
                   preparar_hoja)


def fila(ws, row, label, value=None, calculated=False):
    for c in range(1, 10):
        celda(ws, row, c, fill=CALC_FILL if calculated else None)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
    ws.merge_cells(start_row=row, start_column=8, end_row=row, end_column=9)
    ws.cell(row, 1, label)
    ws.cell(row, 8, value)
    ws.cell(row, 8).number_format = '0.000'
    ws.row_dimensions[row].height = 22


def nuevo(title):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Reporte'
    preparar_hoja(ws, [14] * 9)
    cabecera_institucional(ws, 9)
    banda(ws, 8, 1, 9, title, fill=OSCURO, alto=28)
    mapa = []
    for r, (key, label) in enumerate([
        ('codigo_ensayo', 'Código de ensayo'), ('proyecto_nombre', 'Proyecto'),
        ('tramo_nombre', 'Tramo / ubicación'), ('calicata', 'Calicata'),
        ('estrato', 'Estrato'), ('progresiva', 'Progresiva'),
        ('fecha_muestreo', 'Fecha de muestreo')], 10):
        for c in range(1, 10): celda(ws, r, c)
        ws.merge_cells(start_row=r,start_column=1,end_row=r,end_column=2)
        ws.merge_cells(start_row=r,start_column=3,end_row=r,end_column=9)
        ws.cell(r,1,label)
        ws.cell(r,3).font = Font(name='Calibri', size=9)
        ws.row_dimensions[r].height = 54 if key == 'proyecto_nombre' else 22
        mapa.append((f'meta.{key}', f'C{r}', 'fecha' if key == 'fecha_muestreo' else 'texto',
                     'dd/mm/yyyy' if key == 'fecha_muestreo' else None))
    return wb, ws, mapa


def guardar(wb, ws, mapa, key, last):
    for c, label in [(1,'ESP. ENSAYOS GEOTÉCNICOS'),(4,'ESP. SUELOS Y PAVIMENTOS'),(7,'SUPERVISOR')]:
        ws.merge_cells(start_row=last+3,start_column=c,end_row=last+3,end_column=c+2)
        celda(ws,last+3,c,label,font=Font(name='Calibri',size=8,bold=True))
    last += 4
    hoja_oculta_mapa(wb, mapa)
    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    wb.calculation.calcMode = 'auto'
    ws.print_area = f'A1:I{last}'
    ws.page_setup.fitToHeight = 1
    os.makedirs(os.path.join(DIR_PLANTILLAS, 'base'), exist_ok=True)
    wb.save(os.path.join(DIR_PLANTILLAS, 'base', f'base_{key}.xlsx'))
    # El proyecto compartido solo busca Reporte y _GRAFICOS por nombre.
    # Reutilizamos sus eventos de apertura; no importamos macros desconocidas.
    donor = load_workbook(os.path.join(DIR_PLANTILLAS, 'informe_equivalente_arena.xlsm'), keep_vba=True)
    wb.vba_archive = donor.vba_archive
    wb.code_name = donor.code_name
    ws.sheet_properties.codeName = donor['Reporte'].sheet_properties.codeName
    output = os.path.join(DIR_PLANTILLAS, f'informe_{key}.xlsm')
    wb.save(output)
    wb.vba_archive.close()
    donor.close()
    print(f'OK {output}: {len(mapa)} rutas')


def cono_arena():
    wb, ws, mapa = nuevo('DENSIDAD DE CAMPO - CONO DE ARENA (MTC E 124)')
    banda(ws, 18, 1, 9, 'DATOS DE CAMPO Y CALIBRACIÓN')
    fields = [
        ('peso_arena_frasco_lleno', 'Frasco + arena antes de excavar (g)'),
        ('peso_arena_cono', 'Arena que llena el cono, calibración (g)'),
        ('peso_frasco_lleno_hueco', 'Frasco + arena después de excavar (g)'),
        ('peso_molde', 'Molde de calibración vacío (g)'),
        ('peso_molde_arena', 'Molde de calibración + arena (g)'),
        ('volumen_molde', 'Volumen del molde de calibración (cm³)'),
        ('peso_suelo_hueco', 'Suelo extraído del hueco (g)'),
        ('tara', 'Tara de la cápsula (g)'),
        ('tara_humedo', 'Cápsula + suelo húmedo (g)'),
        ('tara_seco', 'Cápsula + suelo seco (g)'),
        ('mds_referencia', 'MDS del Proctor de referencia (g/cm³)')]
    for r, (key, label) in enumerate(fields, 19):
        fila(ws, r, label)
        mapa.append((f'datos.tables.cono_arena.muestra.{key}', f'H{r}', 'numero', '0.000'))
    banda(ws, 31, 1, 9, 'RESULTADOS')
    formulas = [
        ('Densidad de arena (g/cm³)', '=IF(AND(COUNT(H22:H24)=3,H24>0,H23>H22),(H23-H22)/H24,"")'),
        ('Arena en el hueco (g)', '=IF(AND(COUNT(H19:H21)=3,H19-H20-H21>0),H19-H20-H21,"")'),
        ('Volumen del hueco (cm³)', '=IF(AND(ISNUMBER(H32),ISNUMBER(H33),H32>0),H33/H32,"")'),
        ('Densidad húmeda (g/cm³)', '=IF(AND(ISNUMBER(H25),ISNUMBER(H34),H25>0,H34>0),H25/H34,"")'),
        ('Humedad w (%)', '=IF(AND(COUNT(H26:H28)=3,H28>H26,H27>=H28),(H27-H28)/(H28-H26)*100,"")'),
        ('Densidad seca (g/cm³)', '=IF(AND(ISNUMBER(H35),ISNUMBER(H36)),H35/(1+H36/100),"")'),
        ('Compactación (%)', '=IF(AND(ISNUMBER(H37),ISNUMBER(H29),H29>0),H37/H29*100,"")')]
    for r, (label, formula) in enumerate(formulas, 32):
        fila(ws, r, label, formula, True)
    ws['H33'].number_format = ws['H34'].number_format = '0.0'
    ws['H36'].number_format = '0.00'
    ws['H38'].number_format = '0.0'
    guardar(wb, ws, mapa, 'cono_arena', 39)


def lwd():
    wb, ws, mapa = nuevo('DEFLECTÓMETRO LIGERO LWD (ASTM E 2583)')
    banda(ws, 18, 1, 9, 'PARÁMETROS DEL EQUIPO')
    for r, key, label in [(19, 'radio_placa_mm', 'Radio de la placa (mm)'),
                           (20, 'sigma_mpa', 'Tensión de impacto configurada en el equipo (MPa)')]:
        fila(ws, r, label)
        mapa.append((f'datos.general_fields.{key}', f'H{r}', 'numero', '0.000'))
    banda(ws, 22, 1, 9, 'MEDICIONES')
    for c, label in [(1, 'Medición'), (4, 'Deflexión (mm)'), (7, 'Evd (MPa)')]:
        ws.merge_cells(start_row=23, start_column=c, end_row=23, end_column=c+2)
        celda(ws, 23, c, label, fill=OSCURO, font=Font(name='Calibri',size=9,color='FFFFFF',bold=True))
    for i, r in enumerate(range(24, 29), 1):
        for c in [1,4,7]:
            for cc in range(c,c+3): celda(ws,r,cc)
            ws.merge_cells(start_row=r,start_column=c,end_row=r,end_column=c+2)
        ws.cell(r,1,f'Medición {i}')
        ws.cell(r,4).number_format='0.000'
        ws.cell(r,7,f'=IF(AND(ISNUMBER(D{r}),D{r}>0,COUNT($H$19:$H$20)=2,$H$19>0,$H$20>0),1.5*$H$19*$H$20/D{r},"")')
        ws.cell(r,7).number_format='0.0'
        mapa.append((f'datos.tables.mediciones.l{i}.deflexion_mm',f'D{r}','numero','0.000'))
    banda(ws, 30, 1, 9, 'RESULTADOS')
    fila(ws,31,'Mediciones válidas','=COUNT(G24:G28)',True)
    ws['H31'].number_format='0'
    fila(ws,32,'Evd promedio (MPa)','=IF(COUNT(G24:G28)>0,AVERAGE(G24:G28),"")',True)
    ws['H32'].number_format='0.0'
    fila(ws,34,'Configuración de placa y tensión según certificado del equipo.')
    guardar(wb,ws,mapa,'lwd',35)


if __name__ == '__main__':
    cono_arena()
    lwd()
