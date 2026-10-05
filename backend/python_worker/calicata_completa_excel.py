# -*- coding: utf-8 -*-
"""Consolidado por calicata, complementario al maestro original.

Payload: {meta, estratos:[payloadFicha], fotos:[{ruta_local, descripcion}],
          ensayos:[{id,codigo,tipo,estrato,estado}]}.
Solo acepta imágenes locales dentro --imagenes-dir; no descarga URLs.
"""
import argparse
import io
import json
from pathlib import Path
from urllib.parse import urlparse

from openpyxl import Workbook
from openpyxl.drawing.image import Image
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.pagebreak import Break
from PIL import Image as PILImage

from ficha_calicata_excel import construir


def agregar_fotos(wb, fotos, imagenes_dir=None):
    """Inserta miniaturas y registra las imágenes omitidas sin acceso a red."""
    if not fotos:
        return []
    ws = wb.create_sheet('Fotografías')
    for c in 'ABCDEFGHI':
        ws.column_dimensions[c].width = 12
    ws.sheet_view.showGridLines = False
    ws.page_setup.paperSize = 9
    ws.page_setup.fitToWidth = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.merge_cells('A1:I1')
    ws['A1'] = 'REGISTRO FOTOGRÁFICO DE CALICATA'
    ws['A1'].font = Font(name='Calibri',size=12,bold=True)
    root = Path(imagenes_dir).resolve() if imagenes_dir else None
    avisos = []
    row = 3
    if len(fotos) > 40:
        avisos.append('Se incluyen como máximo 40 fotografías por calicata.')
    for i, foto in enumerate(fotos[:40], 1):
        local = foto.get('ruta_local') if isinstance(foto, dict) else None
        descripcion = foto.get('descripcion') if isinstance(foto, dict) else None
        ws.merge_cells(start_row=row,start_column=1,end_row=row,end_column=9)
        ws.cell(row,1,f'Foto {i}: {descripcion or "Calicata"}')
        ws.cell(row,1).alignment = Alignment(wrap_text=True,vertical='center')
        ws.row_dimensions[row].height = 28
        if not local or not root:
            message = f'Foto {i}: imagen no disponible localmente.'
            avisos.append(message)
            ws.cell(row+1,1,message)
            url = foto.get('url') if isinstance(foto, dict) else None
            if isinstance(url,str) and urlparse(url).scheme in ('http','https'):
                ws.cell(row+2,1,'Abrir fotografía de origen').hyperlink=url
                ws.cell(row+2,1).style='Hyperlink'
            row += 4
            continue
        path = Path(local).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            message = f'Foto {i}: ruta fuera del directorio permitido o inexistente.'
            avisos.append(message)
            ws.cell(row+1,1,message)
            row += 4
            continue
        if path.stat().st_size > 15 * 1024 * 1024:
            avisos.append(f'Foto {i}: excede 15 MB.')
            ws.cell(row+1,1,'Imagen omitida: supera el límite de tamaño.')
            row += 4
            continue
        try:
            with PILImage.open(path) as source:
                if source.width * source.height > 30_000_000:
                    raise ValueError('Imagen excede 30 millones de píxeles')
                source.thumbnail((680,420))
                thumbnail = source.convert('RGB')
                stream = io.BytesIO()
                thumbnail.save(stream,format='JPEG',quality=85)
                stream.seek(0)
                img = Image(stream)
                ws.add_image(img,f'A{row+1}')
        except (OSError,ValueError,PILImage.DecompressionBombError) as exc:
            avisos.append(f'Foto {i}: archivo de imagen inválido ({type(exc).__name__}).')
            ws.cell(row+1,1,'Imagen omitida: archivo inválido.')
            row += 4
            continue
        for r in range(row+1,row+23):
            ws.row_dimensions[r].height = 15
        row += 25
        ws.row_breaks.append(Break(id=row-1))
    ws.print_area = f'A1:I{row}'
    return avisos


def generar(payload, salida, imagenes_dir=None):
    fichas = payload.get('estratos') or []
    if len(fichas) > 100:
        raise ValueError('Máximo 100 estratos por entregable de calicata')
    wb = Workbook()
    resumen = wb.active
    resumen.title = 'Resumen calicata'
    resumen.sheet_view.showGridLines = False
    resumen.append(['CONSOLIDADO DE MECÁNICA DE SUELOS'])
    resumen['A1'].font = Font(name='Calibri',size=14,bold=True)
    meta = payload.get('meta') or {}
    resumen.append(['Calicata',meta.get('calicata') or meta.get('progresiva') or meta.get('codigo')])
    resumen.append(['Tramo',meta.get('tramo_nombre')])
    resumen.append(['Proyecto',meta.get('proyecto_nombre')])
    resumen.append(['Estrato','Profundidad','SUCS','AASHTO','MDS (g/cm³)','OCH (%)','CBR (%)'])
    for cell in resumen[5]:
        cell.fill=PatternFill('solid',fgColor='334155')
        cell.font=Font(name='Calibri',color='FFFFFF',bold=True)
    for i, ficha in enumerate(fichas,1):
        ws = wb.create_sheet()
        construir(ficha,ws)
        # El builder de ficha fija su título; después asignamos un nombre único.
        ws.title=f'Estrato {i}'
        m = ficha.get('meta') or {}
        row = 5+i
        resumen.append([m.get('estrato') or f'Estrato {i}',m.get('profundidad')])
        for c, source in [(3,'B18'),(4,'B19'),(5,'B22'),(6,'B23'),(7,'B24')]:
            resumen.cell(row,c,f"='{ws.title}'!{source}")
            resumen.cell(row,c).number_format = '0.000' if c==5 else '0.0' if c in (6,7) else 'General'
        resumen.cell(row,1).hyperlink=f"#'{ws.title}'!A1"
        resumen.cell(row,1).style='Hyperlink'
    if not fichas:
        resumen.append(['Sin estratos registrados'])
    for c in 'ABCDEFG':
        resumen.column_dimensions[c].width=24 if c in 'AB' else 18
    resumen.freeze_panes='C6'
    resumen.page_setup.paperSize=9
    resumen.page_setup.orientation='landscape'
    resumen.page_setup.fitToWidth=1
    resumen.sheet_properties.pageSetUpPr.fitToPage=True
    resumen.print_area=f'A1:G{resumen.max_row}'
    ensayos=payload.get('ensayos') or []
    if ensayos:
        inventario=wb.create_sheet('Ensayos incluidos')
        inventario.append(['ID','Código','Tipo','Estrato','Estado'])
        for e in ensayos:
            inventario.append([e.get(k) for k in ('id','codigo','tipo','estrato','estado')])
        for c in 'ABCDE': inventario.column_dimensions[c].width=25
        inventario.freeze_panes='A2'
    avisos=agregar_fotos(wb,payload.get('fotos') or [],imagenes_dir)
    if avisos:
        observaciones=wb.create_sheet('Observaciones fotos')
        observaciones.append(['Imágenes no incorporadas'])
        for aviso in avisos: observaciones.append([aviso])
        observaciones.column_dimensions['A'].width=85
    # Todos los textos importados quedan literales. Sólo el resumen contiene
    # fórmulas creadas explícitamente por este worker.
    for sheet in wb:
        for row in sheet:
            for cell in row:
                authored_formula = (sheet is resumen and 6 <= cell.row < 6+len(fichas)
                                    and 3 <= cell.column <= 7)
                if isinstance(cell.value,str) and not authored_formula:
                    cell.data_type='s'
    wb.calculation.fullCalcOnLoad=True
    wb.calculation.forceFullCalc=True
    wb.save(salida)
    return {'estratos':len(fichas),'avisos':avisos}


if __name__ == '__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--payload',required=True)
    ap.add_argument('--salida',required=True)
    ap.add_argument('--imagenes-dir')
    args=ap.parse_args()
    with open(args.payload,encoding='utf-8') as stream: payload=json.load(stream)
    print(json.dumps(generar(payload,args.salida,args.imagenes_dir),ensure_ascii=False))
