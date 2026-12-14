# -*- coding: utf-8 -*-
"""Generador del Maestro MTC de mecánica de suelos (runtime).

Lee el payload NDJSON emitido por backend/services/maestroSuelosService.js e
inyecta los datos en las hojas BD del maestro integrado mediante EDICIÓN
DIRECTA del XML de cada hoja dentro del .xlsm. No se usa openpyxl para
escribir: re-guardar con openpyxl perdería formas, botones de macros e
imágenes WMF del maestro original. VBA, dibujos, gráficos y estilos quedan
intactos byte a byte salvo los sheetData y workbook.xml modificados.

Los cálculos NO se hacen aquí: son fórmulas vivas que Excel recalcula al
abrir (fullCalcOnLoad).

Uso:
  python excel_maestro.py --payload payload.ndjson --output salida.xlsm \
      [--plantilla backend/templates/maestro_integrado.xlsm]
"""
import argparse
import json
import re
import shutil
import sys
import zipfile
import math
import copy
import posixpath
from datetime import datetime
from pathlib import Path

from lxml import etree as LET

sys.path.insert(0, str(Path(__file__).resolve().parent))
import maestro_mapeo as M
import cbr_variantes as CV
import proctor_abc_maestro as PA
import maestro_proctor_duplicados as PD

BACKEND_DIR = Path(__file__).resolve().parent.parent
PLANTILLA_DEFAULT = BACKEND_DIR / 'templates' / 'maestro_integrado.xlsm'
NS_MAIN = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
NS_REL_DOC = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
NS_PKG_REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
EPOCH = datetime(1899, 12, 30)


class Avisos:
    def __init__(self):
        self.lista = []
        self._vistos = set()

    def add(self, mensaje):
        if mensaje not in self._vistos:
            self._vistos.add(mensaje)
            self.lista.append(mensaje)


def col_a_numero(letras):
    total = 0
    for c in letras:
        total = total * 26 + (ord(c) - 64)
    return total


def numero_a_col(n):
    salida = ''
    while n:
        n, resto = divmod(n - 1, 26)
        salida = chr(65 + resto) + salida
    return salida


def parsear_coord(ref):
    letras = ''.join(ch for ch in ref if ch.isalpha())
    fila = int(''.join(ch for ch in ref if ch.isdigit()))
    return col_a_numero(letras), fila


def serial_fecha(valor):
    base = (valor - EPOCH).days + (valor - EPOCH).seconds / 86400.0
    return base if base >= 0 else None


class HojaXML:
    """Modelo editable del sheetData de una hoja (solo las celdas existentes y
    las nuevas que el mapeo escriba; el resto del XML se preserva tal cual).

    lxml es obligatorio aquí: re-serializa con las declaraciones de namespaces
    originales del documento (x14, xr2, xr3...). ElementTree las omite cuando
    nadie las usa fuera de mc:Ignorable y Excel rechaza el archivo."""

    def __init__(self, xml_bytes, nombre):
        self.nombre = nombre
        self.root = LET.fromstring(xml_bytes)
        self.ns = {'m': NS_MAIN}
        self.sheet_data = self.root.find('m:sheetData', self.ns)
        if self.sheet_data is None:
            self.sheet_data = LET.SubElement(self.root, f'{{{NS_MAIN}}}sheetData')
        self.celdas = {}     # (col, fila) -> elemento <c>
        self.formulas = set()
        self.estilos = {}    # (col, fila) -> atributo s
        self.filas = {}      # fila -> elemento <row>
        self._indexar()

    def _indexar(self):
        for row in self.sheet_data.findall('m:row', self.ns):
            fila = int(row.get('r'))
            self.filas[fila] = row
            for c in row.findall('m:c', self.ns):
                col, r = parsear_coord(c.get('r'))
                self.celdas[(col, r)] = c
                if c.get('s') is not None:
                    self.estilos[(col, r)] = c.get('s')
                if c.find('m:f', self.ns) is not None:
                    self.formulas.add((col, r))

    def valor(self, col, fila):
        c = self.celdas.get((col, fila))
        if c is None:
            return None
        if c.find('m:f', self.ns) is not None:
            return {'formula': True}
        tipo = c.get('t')
        v = c.find('m:v', self.ns)
        if tipo == 'inlineStr':
            is_el = c.find('m:is', self.ns)
            t = is_el.find('m:t', self.ns) if is_el is not None else None
            return t.text if t is not None and t.text else ''
        if v is None or v.text is None:
            return ''
        return v.text

    def tiene_formula(self, col, fila):
        return (col, fila) in self.formulas

    def escribir(self, col, fila, valor):
        """Escribe un valor respetando el estilo existente (o heredando el de
        la fila superior de la misma columna). Devuelve True si escribió."""
        if self.tiene_formula(col, fila):
            return False
        row = self.filas.get(fila)
        if row is None:
            row = LET.Element(f'{{{NS_MAIN}}}row', {'r': str(fila)})
            self.filas[fila] = row
        c = self.celdas.get((col, fila))
        if c is None:
            c = LET.SubElement(row, f'{{{NS_MAIN}}}c')
            c.set('r', f'{numero_a_col(col)}{fila}')
            self.celdas[(col, fila)] = c
            # Heredar el formato numérico de las filas superiores de la columna
            # (las filas limpiadas pueden no tener celdas por varios renglones).
            for delta in range(1, 31):
                estilo_arriba = self.estilos.get((col, fila - delta))
                if estilo_arriba is not None:
                    c.set('s', estilo_arriba)
                    self.estilos[(col, fila)] = estilo_arriba
                    break
        for hijo in list(c):
            c.remove(hijo)
        c.attrib.pop('t', None)
        if isinstance(valor, datetime):
            serial = serial_fecha(valor)
            if serial is None:
                return False
            c.set('t', 'n')
            LET.SubElement(c, f'{{{NS_MAIN}}}v').text = str(int(serial * 86400) / 86400 if serial % 1 else int(serial))
        elif isinstance(valor, bool):
            c.set('t', 'b')
            LET.SubElement(c, f'{{{NS_MAIN}}}v').text = '1' if valor else '0'
        elif isinstance(valor, (int, float)):
            LET.SubElement(c, f'{{{NS_MAIN}}}v').text = str(valor)
        else:
            texto = str(valor)
            c.set('t', 'inlineStr')
            is_el = LET.SubElement(c, f'{{{NS_MAIN}}}is')
            t = LET.SubElement(is_el, f'{{{NS_MAIN}}}t')
            t.text = texto
            t.tail = None
        return True

    def escribir_formula(self, ref, formula):
        """Sólo para enlaces/cálculos explícitos del generador, jamás payload."""
        col,fila=parsear_coord(ref)
        self.formulas.discard((col,fila))
        self.escribir(col,fila,'')
        c=self.celdas[(col,fila)]
        for child in list(c): c.remove(child)
        c.attrib.pop('t',None)
        LET.SubElement(c,f'{{{NS_MAIN}}}f').text=formula.lstrip('=')
        self.formulas.add((col,fila))

    def limpiar_constantes(self, primera_fila, primera_col=1, ultima_col=None):
        for (col,fila),cell in self.celdas.items():
            if fila>=primera_fila and col>=primera_col and (ultima_col is None or col<=ultima_col) and not self.tiene_formula(col,fila):
                for child in list(cell): cell.remove(child)
                cell.attrib.pop('t',None)

    def invalidar_cache(self):
        for key in self.formulas:
            cell=self.celdas[key]
            for val in cell.findall('m:v',self.ns): cell.remove(val)

    def serializar(self):
        padre = self.sheet_data
        for fila in sorted(self.filas):
            row = self.filas[fila]
            if row.getparent() is padre:
                padre.remove(row)
            padre.append(row)
            row[:] = sorted(row, key=lambda c: parsear_coord(c.get('r'))[0])
        # La dimensión OOXML de _MAPA y otras BD puede quedar fijada a los
        # datos del baseline. Si añadimos filas fuera de ese rango Excel puede
        # rechazar el paquete aunque ZIP y openpyxl lo acepten. Extender sólo
        # hacia afuera y nunca recortar la dimensión original.
        dimension=self.root.find('m:dimension',self.ns)
        if dimension is not None and self.celdas:
            limites=dimension.get('ref','').split(':')
            try:
                inicio=parsear_coord(limites[0].replace('$',''))
                fin=parsear_coord(limites[-1].replace('$',''))
            except (ValueError,IndexError):
                inicio=fin=(1,1)
            c0=min(inicio[0],*(c for c,_ in self.celdas))
            f0=min(inicio[1],*(f for _,f in self.celdas))
            c1=max(fin[0],*(c for c,_ in self.celdas))
            f1=max(fin[1],*(f for _,f in self.celdas))
            dimension.set('ref',f'{numero_a_col(c0)}{f0}:{numero_a_col(c1)}{f1}')
        return LET.tostring(self.root, xml_declaration=True, encoding='UTF-8', standalone=True)


def ruta_hojas(zip_libro):
    """nombre_de_hoja -> ruta interna del sheet XML (workbook.xml + rels)."""
    wb_xml = LET.fromstring(zip_libro.read('xl/workbook.xml'))
    rels = LET.fromstring(zip_libro.read('xl/_rels/workbook.xml.rels'))
    objetivos = {rel.get('Id'): rel.get('Target') for rel in rels
                 if rel.get('Type', '').endswith('/worksheet')}
    salida = {}
    for hoja in wb_xml.find(f'{{{NS_MAIN}}}sheets'):
        rid = hoja.get(f'{{{NS_REL_DOC}}}id')
        destino = objetivos.get(rid, '')
        if destino.startswith('/'):
            destino = destino[1:]
        elif not destino.startswith('xl/'):
            destino = 'xl/' + destino
        salida[hoja.get('name')] = destino
    return salida


def activar_recalculo(zip_libro, destino, xml_bytes):
    texto = xml_bytes.decode('utf-8')
    if '<calcPr' in texto:
        if 'fullCalcOnLoad' in texto:
            texto = re.sub(r'fullCalcOnLoad="[^"]*"', 'fullCalcOnLoad="1"', texto)
        else:
            texto = texto.replace('<calcPr', '<calcPr fullCalcOnLoad="1"', 1)
    else:
        texto = texto.replace('</workbook>', '<calcPr fullCalcOnLoad="1"/></workbook>')
    return texto.encode('utf-8')


def resolver(datos, ruta):
    actual = datos
    partes=ruta.split('.')
    for i,parte in enumerate(partes):
        if isinstance(actual,dict) and '.'.join(partes[i:]) in actual:
            return actual['.'.join(partes[i:])]
        if isinstance(actual, dict) and parte in actual:
            actual = actual[parte]
        else:
            return None
    return actual


CAMPOS_TEXTO = re.compile(r'^(codigo.*|capsula_nro|gradacion|nombre|lado)$', re.I)


def valor_numerico(val, campo=''):
    """Los identificadores (códigos de cápsula, molde, gradación) permanecen
    como texto aunque parezcan números; el resto se normaliza a float."""
    if isinstance(val, bool) or val is None or val == '':
        return None
    if isinstance(val, (int, float)):
        return val if math.isfinite(val) else None
    if CAMPOS_TEXTO.search(campo or ''):
        return str(val)
    try:
        parsed=float(str(val).replace(',', '.'))
        return parsed if math.isfinite(parsed) else None
    except ValueError:
        return val


def buscar_valor(datos, celda_mapa, avisos, config_key):
    val = resolver(datos, f'tables.{celda_mapa["tabla"]}.{celda_mapa["campo"]}')
    if val is None:
        # general_fields (y cualquier grupo hermano de tables) va sin prefijo
        val = resolver(datos, f'{celda_mapa["tabla"]}.{celda_mapa["campo"]}')
    if val is not None:
        return val
    tabla = celda_mapa['tabla'].rsplit('.', 1)[0]
    for alias in M.ALIAS_TABLA.get(tabla, []):
        val = resolver(datos, f'tables.{alias}.{celda_mapa["tabla"].rsplit(".", 1)[1]}.{celda_mapa["campo"]}')
        if val is not None:
            return val
    for alias_campo in M.ALIAS_CAMPO.get(celda_mapa['campo'], []):
        val = resolver(datos, f'tables.{celda_mapa["tabla"]}.{alias_campo}')
        if val is not None:
            return val
    disponible = list((datos.get('tables') or {}).keys()) if isinstance(datos, dict) else []
    avisos.add(f'{config_key}: sin valor para tables.{celda_mapa["tabla"]}.{celda_mapa["campo"]} '
               f'(tablas disponibles: {disponible or "ninguna"})')
    return None


def valor_texto_xml(cell,strings):
    if cell.get('t')=='s':
        v=cell.find(f'{{{NS_MAIN}}}v')
        return strings[int(v.text)] if v is not None else ''
    return ''.join(cell.itertext())


def sanear_variantes_legacy(hojas):
    """Las formas antiguas son referencias, no lecturas de la selección.

    Se conservan etiquetas, normas, estilos y fórmulas; se borran lecturas
    y calibraciones literales del proyecto antiguo. Nunca reutilizarlas.
    """
    for nombre in ('Cbr (ANILLO)','Cbr(inalterado)','Cbr_A25'):
        if nombre not in hojas: continue
        hoja=hojas[nombre]
        a25=nombre=='Cbr_A25'
        norm_rows={17,18} if a25 else {16,17}
        for (col,row),cell in hoja.celdas.items():
            if hoja.tiene_formula(col,row): continue
            tipo=cell.get('t')
            # Cuerpo: masas, moldes, lecturas y expansiones. Las filas de
            # número de capas/golpes son parámetros normativos, no muestra.
            input_body=5<=col<=15 and 15<=row<=60 and row not in norm_rows and tipo in (None,'n','e','str')
            # Tablas a la derecha contienen moldes, discos y calibraciones.
            # Las etiquetas de texto se mantienen; números no son defaults.
            calibration=col>=17 and tipo in (None,'n','e','str')
            disc=23<=col<=24 and 4<=row<=7
            if input_body or calibration or disc:
                for child in list(cell): cell.remove(child)
                cell.attrib.pop('t',None)
        for ref in ('C4','F4','I4','L4','O4'):
            hoja.escribir_formula(ref,f'Res!{ref}')
        for col in (5,9,13):
            # Identificadores de moldes pueden ser texto en sharedStrings.
            ref=f'{numero_a_col(col)}{16 if a25 else 15}'
            cell=hoja.celdas.get(parsear_coord(ref))
            if cell is not None and not hoja.tiene_formula(*parsear_coord(ref)):
                for child in list(cell): cell.remove(child)
                cell.attrib.pop('t',None)


def agregar_anexos(zip_entrada,rutas,hojas,ensayos,meta,avisos):
    """Clona hojas nativas del baseline. Imágenes y estilos ya forman parte
    del maestro; sus dibujos se copian con relación propia para cada hoja."""
    wb=LET.fromstring(zip_entrada.read('xl/workbook.xml'))
    rels=LET.fromstring(zip_entrada.read('xl/_rels/workbook.xml.rels'))
    content=LET.fromstring(zip_entrada.read('[Content_Types].xml'))
    nsct='http://schemas.openxmlformats.org/package/2006/content-types'
    sheets=wb.find(f'{{{NS_MAIN}}}sheets')
    for sheet in sheets:
        if sheet.get('name') in ('Cbr (ANILLO)','Cbr(inalterado)','Cbr_A25'):
            sheet.set('state','hidden')
    next_id=max(int(s.get('sheetId')) for s in sheets)+1
    additions={}
    strings=[]
    if 'xl/sharedStrings.xml' in zip_entrada.namelist():
        strings=[''.join(s.itertext()) for s in LET.fromstring(zip_entrada.read('xl/sharedStrings.xml'))]
    mapa={}
    anexos={**M.ANEXOS,**M.ANEXOS_VARIANTES,**M.ANEXOS_PROCTOR,
            'proctor_independiente': ('F_PR', None, 'Proctor')}
    if '_MAPA' not in rutas: raise ValueError('La plantilla maestro no contiene _MAPA; reconstruya anexos')
    for row in hojas['_MAPA'].sheet_data.findall(f'{{{NS_MAIN}}}row')[1:]:
        vals=[valor_texto_xml(c,strings) for c in row.findall(f'{{{NS_MAIN}}}c')]
        if len(vals)>=4 and vals[0] in M.ANEXOS: mapa.setdefault(vals[0],[]).append((vals[1],vals[3]))
    avisos_rows=[]
    for ensayo in ensayos:
        key=ensayo.get('config_key')
        if key not in anexos or ensayo.get('calicata',{}).get('parent_type') not in (None,'progresiva'): continue
        tpl,_,prefix=anexos[key]
        if tpl is not None and tpl not in rutas: raise ValueError(f'La plantilla no tiene anexo {tpl}')
        nombre=f'{prefix} {ensayo["id"]}'[:31]
        if key in M.ANEXOS_PROCTOR:
            root=LET.Element(f'{{{NS_MAIN}}}worksheet',nsmap={None:NS_MAIN,'r':NS_REL_DOC})
            LET.SubElement(root,f'{{{NS_MAIN}}}sheetData')
            hoja=HojaXML(LET.tostring(root),nombre)
        else:
            # Clonar la versión ya ajustada al alcance del payload, no el
            # XML original cuyos VLOOKUP sólo cubrían 18 calicatas.
            hoja=HojaXML(hojas[tpl].serializar() if key=='proctor_independiente'
                         else zip_entrada.read(rutas[tpl]),nombre)
        prop=hoja.root.find('m:sheetPr',hoja.ns)
        if prop is not None: prop.attrib.pop('codeName',None)
        cal=ensayo.get('calicata') or {}
        est=ensayo.get('estrato') or {}
        proy=meta.get('proyecto') or {}
        datos={'datos':ensayo.get('datos_ensayo') or {},'meta':{
            'codigo_ensayo':ensayo.get('codigo_ensayo') or str(ensayo['id']),
            'proyecto_nombre':proy.get('nombre_proyecto'),'tramo_nombre':ensayo.get('tramo',{}).get('nombre'),
            'calicata':cal.get('codigo') or cal.get('nombre'),'estrato':est.get('nombre') or str(est.get('orden') or ''),
            'progresiva':cal.get('codigo'),'fecha_muestreo':cal.get('fecha_ejecucion'),
            'profundidad':f'{est.get("cota_inicial", "")} - {est.get("cota_final", "")}',
            'lado':cal.get('lado'),'coordenada_este':cal.get('coordenada_este'),
            'coordenada_norte':cal.get('coordenada_norte'), 'solicitante':proy.get('solicitante'),
            'distrito':proy.get('distrito'),'provincia':proy.get('provincia'),'departamento':proy.get('departamento')}}
        for ruta,ref in mapa.get(key,[]):
            val=resolver(datos,ruta)
            if val is None or val=='': continue
            col,row=parsear_coord(ref)
            if ruta.endswith('fecha_muestreo'): val=M.fecha_a_datetime(val)
            elif ruta.startswith('datos.'): val=valor_numerico(val,ruta.rsplit('.',1)[-1])
            if val is not None: hoja.escribir(col,row,val)
        if key in M.ANEXOS_PROCTOR:
            trazado=PA.poblar(hoja,ensayo,meta)
            avisos.add('Proctor ABC: hojas auxiliares independientes con método y curva calculados; '
                       'la disposición F_PR original no identifica A/B/C y no representa estas hojas.')
            maprow=max(hojas['_MAPA'].filas or {1:None})+1
            for path,ref in trazado:
                for col,val in enumerate((key,path,nombre+'!'+ref,'Contrato '+PA.VERSION),1):
                    hojas['_MAPA'].escribir(col,maprow,val)
                maprow+=1
        if key in M.ANEXOS_VARIANTES:
            trazado=CV.poblar(hoja,ensayo,meta,resolver,parsear_coord,numero_a_col,sanear_variantes_legacy,avisos)
            # Los botones/VML históricos pertenecen al módulo de la hoja
            # original, no al clon sin codeName. No copiar controles activos.
            for tag in ('legacyDrawing','legacyDrawingHF','controls','oleObjects'):
                for element in hoja.root.findall('m:'+tag,hoja.ns):
                    hoja.root.remove(element)
            avisos.add(f'Ensayo {ensayo["id"]}: anexo con fórmulas y curvas propias; botones VBA históricos no copiados al clon.')
            # Trazabilidad de rutas/celdas de los nuevos procedimientos.
            maprow=max(hojas['_MAPA'].filas or {1:None})+1
            for path,ref in trazado:
                for col,val in enumerate((key,path,nombre+'!'+ref,'Contrato '+CV.VERSION),1):
                    hojas['_MAPA'].escribir(col,maprow,val)
                maprow+=1
        if key == 'proctor_independiente':
            trazado=PD.poblar_anexo(hoja,ensayo,M.MAPEO_ENSAYOS['proctor'],buscar_valor,
                                   resolver,valor_numerico,M.fecha_a_datetime,avisos,
                                   parsear_coord,numero_a_col)
            maprow=max(hojas['_MAPA'].filas or {1:None})+1
            for path,ref in trazado:
                for col,val in enumerate((key,path,nombre+'!'+ref,'Proctor independiente'),1):
                    hojas['_MAPA'].escribir(col,maprow,val)
                maprow+=1
        hoja.invalidar_cache()
        dst=f'xl/worksheets/grtc_anexo_{next_id}.xml'
        additions[dst]=hoja.serializar()
        sheetrelpath=(posixpath.join(posixpath.dirname(rutas[tpl]),'_rels',posixpath.basename(rutas[tpl])+'.rels')
                      if tpl is not None else None)
        if key in M.ANEXOS_PROCTOR:
            # Curva XY propia sin cachés del libro fuente ni vínculos externos.
            from openpyxl.chart import ScatterChart, Series, Reference
            from openpyxl import Workbook
            from openpyxl.xml.functions import tostring as chart_xml
            chartbook=Workbook();ws=chartbook.active;ws.title=nombre
            curva=ScatterChart();curva.title='Proctor ABC · densidad seca / humedad'
            curva.x_axis.title='Humedad (%)';curva.y_axis.title='Densidad seca (g/cm³)'
            curva.series.append(Series(Reference(ws,min_col=8,min_row=41,max_row=81),
                                       Reference(ws,min_col=7,min_row=41,max_row=81),title='Curva cúbica'))
            curva.series.append(Series(Reference(ws,min_col=2,max_col=5,min_row=30),
                                       Reference(ws,min_col=2,max_col=5,min_row=29),title='Probetas medidas'))
            chartpath=f'xl/charts/grtc_anexo_{next_id}_proctor.xml'
            additions[chartpath]=LET.tostring(LET.fromstring(chart_xml(curva._write())),
                                             xml_declaration=True,encoding='UTF-8',standalone=True)
            LET.SubElement(content,f'{{{nsct}}}Override',PartName='/'+chartpath,
                           ContentType='application/vnd.openxmlformats-officedocument.drawingml.chart+xml')
            xdr='http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing'
            a='http://schemas.openxmlformats.org/drawingml/2006/main'
            cns='http://schemas.openxmlformats.org/drawingml/2006/chart'
            drawroot=LET.Element(f'{{{xdr}}}wsDr',nsmap={'xdr':xdr,'a':a})
            anchor=LET.SubElement(drawroot,f'{{{xdr}}}twoCellAnchor')
            for tag,col,row in [('from',1,43),('to',11,68)]:
                point=LET.SubElement(anchor,f'{{{xdr}}}{tag}')
                for field,value in [('col',col),('colOff',0),('row',row),('rowOff',0)]:
                    LET.SubElement(point,f'{{{xdr}}}{field}').text=str(value)
            frame=LET.SubElement(anchor,f'{{{xdr}}}graphicFrame',macro='')
            nv=LET.SubElement(frame,f'{{{xdr}}}nvGraphicFramePr')
            LET.SubElement(nv,f'{{{xdr}}}cNvPr',id='1',name='Curva Proctor ABC')
            LET.SubElement(nv,f'{{{xdr}}}cNvGraphicFramePr')
            xf=LET.SubElement(frame,f'{{{xdr}}}xfrm')
            LET.SubElement(xf,f'{{{a}}}off',x='0',y='0')
            LET.SubElement(xf,f'{{{a}}}ext',cx='0',cy='0')
            graphic=LET.SubElement(frame,f'{{{a}}}graphic')
            gd=LET.SubElement(graphic,f'{{{a}}}graphicData',uri=cns)
            LET.SubElement(gd,f'{{{cns}}}chart',{f'{{{NS_REL_DOC}}}id':'rIdProctorCurve'})
            LET.SubElement(anchor,f'{{{xdr}}}clientData')
            drawing=f'xl/drawings/grtc_anexo_{next_id}.xml'
            additions[drawing]=LET.tostring(drawroot,xml_declaration=True,encoding='UTF-8',standalone=True)
            drels=LET.Element(f'{{{NS_PKG_REL}}}Relationships',nsmap={None:NS_PKG_REL})
            LET.SubElement(drels,f'{{{NS_PKG_REL}}}Relationship',Id='rIdProctorCurve',
                           Type=NS_REL_DOC+'/chart',Target=f'../charts/grtc_anexo_{next_id}_proctor.xml')
            additions[f'xl/drawings/_rels/grtc_anexo_{next_id}.xml.rels']=LET.tostring(
                drels,xml_declaration=True,encoding='UTF-8',standalone=True)
            sheetrels=LET.Element(f'{{{NS_PKG_REL}}}Relationships',nsmap={None:NS_PKG_REL})
            LET.SubElement(sheetrels,f'{{{NS_PKG_REL}}}Relationship',Id='rIdProctorDrawing',
                           Type=NS_REL_DOC+'/drawing',Target=f'../drawings/grtc_anexo_{next_id}.xml')
            additions[f'xl/worksheets/_rels/grtc_anexo_{next_id}.xml.rels']=LET.tostring(
                sheetrels,xml_declaration=True,encoding='UTF-8',standalone=True)
            LET.SubElement(hoja.root,f'{{{NS_MAIN}}}drawing',{f'{{{NS_REL_DOC}}}id':'rIdProctorDrawing'})
            additions[dst]=hoja.serializar()
            LET.SubElement(content,f'{{{nsct}}}Override',PartName='/'+drawing,
                           ContentType='application/vnd.openxmlformats-officedocument.drawing+xml')
        elif sheetrelpath in zip_entrada.namelist():
            sheetrels=LET.fromstring(zip_entrada.read(sheetrelpath))
            if key in M.ANEXOS_VARIANTES or key == 'proctor_independiente':
                for rel in list(sheetrels):
                    if rel.get('Type','').rsplit('/',1)[-1] in ('vmlDrawing','control','oleObject','ctrlProp'):
                        sheetrels.remove(rel)
            for rel in sheetrels:
                if rel.get('Type','').endswith('/drawing'):
                    drawing=posixpath.normpath(posixpath.join(posixpath.dirname(rutas[tpl]),rel.get('Target')))
                    newdraw=f'xl/drawings/grtc_anexo_{next_id}.xml'
                    drawroot=LET.fromstring(zip_entrada.read(drawing))
                    if key=='proctor_independiente':
                        # Conservar imágenes estáticas institucionales. Sólo
                        # los controles se excluyen de la copia sin módulo VBA.
                        for node in list(drawroot.iter()):
                            if LET.QName(node).localname=='extLst' and node.getparent() is not None:
                                node.getparent().remove(node)
                    if key in M.ANEXOS_VARIANTES:
                        # CameraTool son fotografías vinculadas al VML del
                        # libro original: duplicarlas rompe IDs y expone cachés
                        # históricos. Conservar gráficos y formas estáticas.
                        for anchor in list(drawroot):
                            if not any(LET.QName(n).localname=='chart' for n in anchor.iter()):
                                drawroot.remove(anchor)
                        # Identificadores extendidos son globales en Excel.
                        # El clon no debe repetir GUIDs del dibujo fuente.
                        for node in list(drawroot.iter()):
                            if LET.QName(node).localname=='extLst' and node.getparent() is not None:
                                node.getparent().remove(node)
                        # Esas hojas sólo contenían cámaras/VML, no curvas
                        # OOXML. Crear una curva XY real de los datos propios.
                        from openpyxl.chart import ScatterChart,Series,Reference
                        from openpyxl import Workbook
                        from openpyxl.xml.functions import tostring as chart_xml
                        chartbook=Workbook();ws=chartbook.active;ws.title=nombre
                        curva=ScatterChart();curva.title='CBR · penetración / esfuerzo';curva.x_axis.title='Penetración (mm)';curva.y_axis.title='Esfuerzo (kgf/cm²)'
                        tipo=ensayo['_cbr_contrato']['tipo'];inal=tipo=='inalterada';start=18 if inal else (48 if tipo=='a25' else 47)
                        for i in range(ensayo['_cbr_contrato']['cantidad']):
                            curva.series.append(Series(Reference(ws,min_col=14 if inal else (6,10,14)[i],min_row=start,max_row=start+11),Reference(ws,min_col=12 if inal else 2,min_row=start,max_row=start+11),title=f'Molde {i+1}'))
                        newchart=f'xl/charts/grtc_anexo_{next_id}_curva.xml'
                        additions[newchart]=LET.tostring(LET.fromstring(chart_xml(curva._write())),xml_declaration=True,encoding='UTF-8',standalone=True)
                        LET.SubElement(content,f'{{{nsct}}}Override',PartName='/'+newchart,ContentType='application/vnd.openxmlformats-officedocument.drawingml.chart+xml')
                        xdr='http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing';a='http://schemas.openxmlformats.org/drawingml/2006/main';cns='http://schemas.openxmlformats.org/drawingml/2006/chart'
                        drawroot=LET.Element(f'{{{xdr}}}wsDr',nsmap={'xdr':xdr,'a':a})
                        anchor=LET.SubElement(drawroot,f'{{{xdr}}}twoCellAnchor')
                        for tag,col,row in [('from',1,32 if inal else 62),('to',13 if inal else 15,45 if inal else 88)]:
                            point=LET.SubElement(anchor,f'{{{xdr}}}{tag}')
                            for field,value in [('col',col),('colOff',0),('row',row),('rowOff',0)]:LET.SubElement(point,f'{{{xdr}}}{field}').text=str(value)
                        frame=LET.SubElement(anchor,f'{{{xdr}}}graphicFrame',macro='');nv=LET.SubElement(frame,f'{{{xdr}}}nvGraphicFramePr');LET.SubElement(nv,f'{{{xdr}}}cNvPr',id='1',name='Curva CBR');LET.SubElement(nv,f'{{{xdr}}}cNvGraphicFramePr')
                        xf=LET.SubElement(frame,f'{{{xdr}}}xfrm');LET.SubElement(xf,f'{{{a}}}off',x='0',y='0');LET.SubElement(xf,f'{{{a}}}ext',cx='0',cy='0')
                        graphic=LET.SubElement(frame,f'{{{a}}}graphic');gd=LET.SubElement(graphic,f'{{{a}}}graphicData',uri=cns);LET.SubElement(gd,f'{{{cns}}}chart',{f'{{{NS_REL_DOC}}}id':'rIdCurva'})
                        LET.SubElement(anchor,f'{{{xdr}}}clientData')
                        dr=LET.Element(f'{{{NS_PKG_REL}}}Relationships',nsmap={None:NS_PKG_REL});LET.SubElement(dr,f'{{{NS_PKG_REL}}}Relationship',Id='rIdCurva',Type=NS_REL_DOC+'/chart',Target=f'../charts/grtc_anexo_{next_id}_curva.xml')
                        additions[f'xl/drawings/_rels/grtc_anexo_{next_id}.xml.rels']=LET.tostring(dr,xml_declaration=True,encoding='UTF-8',standalone=True)
                    additions[newdraw]=LET.tostring(drawroot,xml_declaration=True,encoding='UTF-8',standalone=True)
                    drawingrels=posixpath.join(posixpath.dirname(drawing),'_rels',posixpath.basename(drawing)+'.rels')
                    if drawingrels in zip_entrada.namelist() and key not in M.ANEXOS_VARIANTES:
                        drawrels=LET.fromstring(zip_entrada.read(drawingrels))
                        for n,drel in enumerate(drawrels):
                            if not drel.get('Type','').endswith('/chart'):continue
                            chartpath=posixpath.normpath(posixpath.join(posixpath.dirname(drawing),drel.get('Target')))
                            chart=LET.fromstring(zip_entrada.read(chartpath))
                            nschart='http://schemas.openxmlformats.org/drawingml/2006/chart'
                            for node in chart.iter(f'{{{nschart}}}f'):
                                if node.text:
                                    node.text=node.text.replace("'"+tpl+"'!","'"+nombre+"'!").replace(tpl+'!',"'"+nombre+"'!")
                            for cache in list(chart.iter()):
                                if cache.tag in (f'{{{nschart}}}numCache',f'{{{nschart}}}strCache') or LET.QName(cache).localname=='extLst':
                                    cache.getparent().remove(cache)
                            newchart=f'xl/charts/grtc_anexo_{next_id}_{n}.xml'
                            additions[newchart]=LET.tostring(chart,xml_declaration=True,encoding='UTF-8',standalone=True)
                            drel.set('Target',f'../charts/grtc_anexo_{next_id}_{n}.xml')
                            chartrels=posixpath.join(posixpath.dirname(chartpath),'_rels',posixpath.basename(chartpath)+'.rels')
                            if chartrels in zip_entrada.namelist():
                                additions[f'xl/charts/_rels/grtc_anexo_{next_id}_{n}.xml.rels']=zip_entrada.read(chartrels)
                            LET.SubElement(content,f'{{{nsct}}}Override',PartName='/'+newchart,ContentType='application/vnd.openxmlformats-officedocument.drawingml.chart+xml')
                        additions[f'xl/drawings/_rels/grtc_anexo_{next_id}.xml.rels']=LET.tostring(drawrels,xml_declaration=True,encoding='UTF-8',standalone=True)
                    rel.set('Target',f'../drawings/grtc_anexo_{next_id}.xml')
                    LET.SubElement(content,f'{{{nsct}}}Override',PartName='/'+newdraw,ContentType='application/vnd.openxmlformats-officedocument.drawing+xml')
            additions[f'xl/worksheets/_rels/grtc_anexo_{next_id}.xml.rels']=LET.tostring(sheetrels,xml_declaration=True,encoding='UTF-8',standalone=True)
        rid=f'rIdGRTC{next_id}'
        # Área/títulos de impresión son nombres locales por índice de hoja.
        defined=wb.find(f'{{{NS_MAIN}}}definedNames')
        if defined is not None and tpl is not None:
            tpl_index=next(i for i,s in enumerate(sheets) if s.get('name')==tpl)
            for dn in list(defined):
                if dn.get('localSheetId')==str(tpl_index) and dn.get('name') in ('_xlnm.Print_Area','_xlnm.Print_Titles'):
                    cloned=copy.deepcopy(dn)
                    cloned.set('localSheetId',str(len(sheets)))
                    cloned.text=(cloned.text or '').replace("'"+tpl+"'!","'"+nombre+"'!").replace(tpl+'!',"'"+nombre+"'!")
                    defined.append(cloned)
        LET.SubElement(sheets,f'{{{NS_MAIN}}}sheet',{'name':nombre,'sheetId':str(next_id),f'{{{NS_REL_DOC}}}id':rid})
        LET.SubElement(rels,f'{{{NS_PKG_REL}}}Relationship',Id=rid,Type=NS_REL_DOC+'/worksheet',Target=f'worksheets/grtc_anexo_{next_id}.xml')
        LET.SubElement(content,f'{{{nsct}}}Override',PartName='/'+dst,ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml')
        next_id+=1
    # Índice completo por ensayo: las muestras compartidas no pierden identidad.
    root=LET.Element(f'{{{NS_MAIN}}}worksheet',nsmap={None:NS_MAIN})
    LET.SubElement(root,f'{{{NS_MAIN}}}sheetData')
    indice=HojaXML(LET.tostring(root),'Indice ensayos')
    for col,texto in enumerate(('ID ensayo','Identificador','Código MTC','Progresiva',
                               'Estrato','Tipo','Destino'),1): indice.escribir(col,1,texto)
    for row,ensayo in enumerate(ensayos,2):
        valores=(ensayo['id'],ensayo.get('identificador') or '',ensayo.get('_codigo_mtc') or '',
                 ensayo.get('calicata',{}).get('codigo') or '',ensayo.get('estrato',{}).get('orden') or '',
                 ensayo.get('config_key') or '',ensayo.get('_destino_mtc') or '')
        for col,val in enumerate(valores,1): indice.escribir(col,row,val)
    cols=LET.Element(f'{{{NS_MAIN}}}cols')
    for col,width in enumerate((14,18,23,18,12,26,30),1):
        LET.SubElement(cols,f'{{{NS_MAIN}}}col',min=str(col),max=str(col),width=str(width),customWidth='1')
    indice.root.insert(0,cols)
    LET.SubElement(indice.root,f'{{{NS_MAIN}}}autoFilter',ref=f'A1:G{len(ensayos)+1}')
    dst=f'xl/worksheets/grtc_indice_{next_id}.xml'
    additions[dst]=indice.serializar()
    rid=f'rIdGRTC{next_id}'
    LET.SubElement(sheets,f'{{{NS_MAIN}}}sheet',{'name':'Indice ensayos','sheetId':str(next_id),f'{{{NS_REL_DOC}}}id':rid})
    LET.SubElement(rels,f'{{{NS_PKG_REL}}}Relationship',Id=rid,Type=NS_REL_DOC+'/worksheet',Target=f'worksheets/grtc_indice_{next_id}.xml')
    LET.SubElement(content,f'{{{nsct}}}Override',PartName='/'+dst,ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml')
    next_id+=1
    # Observaciones legibles en el archivo, no únicamente stdout truncado.
    root=LET.Element(f'{{{NS_MAIN}}}worksheet',nsmap={None:NS_MAIN})
    LET.SubElement(root,f'{{{NS_MAIN}}}sheetData')
    obs=HojaXML(LET.tostring(root),'Avisos Geoportal')
    obs.escribir(1,1,'OBSERVACIONES DE INTEGRACIÓN DEL MAESTRO')
    for i,message in enumerate(avisos.lista,2): obs.escribir(1,i,message)
    dst=f'xl/worksheets/grtc_avisos_{next_id}.xml'
    additions[dst]=obs.serializar()
    rid=f'rIdGRTC{next_id}'
    LET.SubElement(sheets,f'{{{NS_MAIN}}}sheet',{'name':'Avisos Geoportal','sheetId':str(next_id),f'{{{NS_REL_DOC}}}id':rid})
    LET.SubElement(rels,f'{{{NS_PKG_REL}}}Relationship',Id=rid,Type=NS_REL_DOC+'/worksheet',Target=f'worksheets/grtc_avisos_{next_id}.xml')
    LET.SubElement(content,f'{{{nsct}}}Override',PartName='/'+dst,ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml')
    calc=wb.find(f'{{{NS_MAIN}}}calcPr')
    if calc is None: calc=LET.SubElement(wb,f'{{{NS_MAIN}}}calcPr')
    calc.set('fullCalcOnLoad','1');calc.set('forceFullCalc','1');calc.set('calcMode','auto')
    additions['xl/workbook.xml']=LET.tostring(wb,xml_declaration=True,encoding='UTF-8',standalone=True)
    additions['xl/_rels/workbook.xml.rels']=LET.tostring(rels,xml_declaration=True,encoding='UTF-8',standalone=True)
    additions['[Content_Types].xml']=LET.tostring(content,xml_declaration=True,encoding='UTF-8',standalone=True)
    return additions


def generar(payload_path, plantilla_path, salida_path):
    avisos = Avisos()
    meta, calicatas, ensayos = {}, [], []
    with open(payload_path, encoding='utf-8') as flujo:
        for linea in flujo:
            linea = linea.strip()
            if not linea:
                continue
            registro = json.loads(linea)
            if registro.get('kind') == 'meta':
                meta = registro
            elif registro.get('kind') == 'calicata':
                calicatas.append(registro)
            elif registro.get('kind') == 'ensayo':
                ensayos.append(registro)
    if not calicatas:
        print('ERROR: el payload no trae calicatas', file=sys.stderr)
        sys.exit(2)

    for registro in calicatas:
        if registro.get('tramo', {}).get('id') is None and meta.get('tramo'):
            registro['tramo'] = meta['tramo']
    calicatas.sort(key=lambda r: (str(r.get('tramo', {}).get('id')), r['calicata']['id']))
    ensayos.sort(key=lambda r: (r['calicata']['id'], r.get('estrato', {}).get('orden') or 0, r['id']))
    # La etiqueta de variante no transforma un procedimiento estándar.
    import unicodedata
    variantes_no_verificadas={}
    for ensayo in ensayos:
        datos=ensayo.get('datos_ensayo') or {}
        key=ensayo.get('config_key')
        if key=='cbr':
            variante=str(resolver(datos,'general_fields.variante_cbr') or '').strip()
            normal=''.join(c for c in unicodedata.normalize('NFKD',variante.lower()) if not unicodedata.combining(c))
            if normal not in ('','estandar','standard'):
                contrato,errores=CV.validar(datos,resolver)
                if errores:
                    variantes_no_verificadas[ensayo['id']]=f'CBR {variante}: '+', '.join(errores[:8])
                else:
                    ensayo['_cbr_contrato']=contrato
                    ensayo['config_key']='cbrvar_'+contrato['tipo']
        elif key=='proctor':
            resultado=ensayo.get('resultado') or {}
            if PA.tiene_procedimiento(datos,resultado,resolver):
                contrato,errores=PA.validar(datos,resultado,resolver)
                if errores:
                    variantes_no_verificadas[ensayo['id']]='Proctor ABC: '+', '.join(errores[:8])
                else:
                    ensayo['_proctor_contrato']=contrato
                    ensayo['config_key']='proctorvar_abc'
    # El formato original aloja un ensayo vigente por familia/muestra.
    # Históricos de esa familia se señalan y contabilizan, nunca se mezclan
    # parcialmente ni se sobrescriben silenciosamente.
    ultima_familia={}
    historicos=set()
    for ensayo in ensayos:
        if ensayo['id'] in variantes_no_verificadas: continue
        if ensayo.get('config_key') in M.ANEXOS or ensayo.get('config_key') in M.ANEXOS_VARIANTES or ensayo.get('config_key') in M.ANEXOS_PROCTOR: continue
        key=PD.clave_version(ensayo)
        rank=(str(ensayo.get('fecha') or ''),int(ensayo['id']))
        anterior=ultima_familia.get(key)
        if anterior is None or rank>anterior[0]: ultima_familia[key]=(rank,ensayo['id'])
    for ensayo in ensayos:
        if ensayo['id'] in variantes_no_verificadas: continue
        if ensayo.get('config_key') in M.ANEXOS or ensayo.get('config_key') in M.ANEXOS_VARIANTES or ensayo.get('config_key') in M.ANEXOS_PROCTOR: continue
        key=PD.clave_version(ensayo)
        if ultima_familia[key][1]!=ensayo['id']:
            historicos.add(ensayo['id'])
            avisos.add(f'Ensayo histórico {ensayo["id"]} ({ensayo.get("config_key")}) omitido de BD: vigente {ultima_familia[key][1]}, seleccionado por fecha e ID.')

    estratos_por_calicata = {r['calicata']['id']: r.get('estratos') or [] for r in calicatas}
    prefijos = {}
    for registro in calicatas:
        id_tramo = registro.get('tramo', {}).get('id')
        if id_tramo is not None and id_tramo not in prefijos:
            prefijos[id_tramo] = M.prefijo_tramo(registro.get('tramo'))
    proyecto = meta.get('proyecto') or {}

    escrituras = 0
    omitidos=0
    tipos_pendientes=set()
    # Una fila BD_ representa una muestra/estrato: sus familias comparten
    # clave. Dos filas con la misma clave harían VLOOKUP devolver una vacía.
    fila_muestra={}
    integrados=0
    integrated_records=[]
    with zipfile.ZipFile(plantilla_path) as zip_entrada:
        rutas = ruta_hojas(zip_entrada)
        hojas = {nombre: HojaXML(zip_entrada.read(ruta), nombre)
                 for nombre, ruta in rutas.items()}
        sanear_variantes_legacy(hojas)
        # La plantilla es limpia, pero también saneamos runtime si se usa una
        # copia ya generada: no mezclar valores de otra selección/proyecto.
        for nombre in ['BD_','BD_t','BD_ENS','GR_DB','LL_DB','HUM_DB','PR_DE_BD','PR_HU_BD','CBR_BD','Ge_DB','Pe_DB',
                       'LLs_DB','BD_GR','BD_LA_2','BD_HU_2','BD_PR_2','BD_CBR_2','CBR_CO_M_BD','CBR_CO_AI_BD','CBR_CO_DI_BD','CBR_CO_EX_BD','CBR_CO_PE_BD']:
            if nombre in hojas: hojas[nombre].limpiar_constantes(3)
        for nombre in ['BD_PR','BD_PR_PE','TRAMO','TRAMO_PE']:
            if nombre in hojas: hojas[nombre].limpiar_constantes(2)

        # --- TRAMO -----------------------------------------------------------
        tramo = hojas['TRAMO']
        fila = 2
        fila_tramo={}
        for id_tramo, prefijo in sorted(prefijos.items(), key=lambda kv: str(kv[0])):
            fila_tramo[id_tramo]=fila
            registro = next(r for r in calicatas if r.get('tramo', {}).get('id') == id_tramo)
            valores = [prefijo, fila - 1, registro['tramo'].get('nombre'),
                       proyecto.get('distrito'), proyecto.get('provincia'),
                       proyecto.get('departamento'), proyecto.get('departamento'),
                       proyecto.get('solicitante'), proyecto.get('nombre_proyecto')]
            for col, valor in enumerate(valores, 1):
                if valor is not None and not tramo.tiene_formula(col, fila):
                    escrituras += tramo.escribir(col, fila, valor)
            fila += 1

        # --- BD_PR ------------------------------------------------------------
        bd_pr = hojas['BD_PR']
        fila = M.FILA_BD_PR
        calicatas_validas = []
        for registro in calicatas:
            calicata = registro['calicata']
            if calicata.get('parent_type') not in (None, 'progresiva'):
                avisos.add(f'calicata {calicata.get("codigo")} ({calicata.get("parent_type")}) omitida: '
                           'el maestro solo cubre calicatas de progresiva')
                continue
            estratos = estratos_por_calicata[calicata['id']]
            if len(estratos) > M.MAX_ESTRATOS_POR_CALICATA:
                avisos.add(f'calicata {calicata.get("codigo")}: excede '
                           f'{M.MAX_ESTRATOS_POR_CALICATA} estratos')
            if fila >= M.MAX_FILA_CALICATA + M.FILA_BD_PR:
                avisos.add('BD_PR: límite de filas del maestro alcanzado')
                break
            calicatas_validas.append(registro)
            prefijo = prefijos[registro['tramo']['id']]
            # Clave ligada al tramo real de la fila, no al selector global J1.
            bd_pr.escribir_formula(f'A{fila}',f'TRAMO!$A${fila_tramo[registro["tramo"]["id"]]}&(1000000+D{fila})')
            fecha = M.fecha_a_datetime(calicata.get('fecha_ejecucion'))
            pares = [(M.COL_BD_PR['fecha'], fecha),
                     (M.COL_BD_PR['numeral'], f'C - {fila - M.FILA_BD_PR + 1:02d}'),
                     (M.COL_BD_PR['progresiva_id'], calicata['id']),
                     (M.COL_BD_PR['nombre'], calicata.get('codigo') or calicata.get('nombre')),
                     (M.COL_BD_PR['lado'], calicata.get('lado')),
                     (M.COL_BD_PR['descripcion'], calicata.get('descripcion')),
                     (M.COL_BD_PR['este'], calicata.get('coordenada_este')),
                     (M.COL_BD_PR['norte'], calicata.get('coordenada_norte')),
                     (M.COL_BD_PR['zona'], calicata.get('zona_utm') or calicata.get('zona')),
                     (M.COL_BD_PR['n_estratos'], len(estratos))]
            if not (calicata.get('zona_utm') or calicata.get('zona')):
                avisos.add(f'Calicata {calicata.get("codigo")}: zona UTM no proporcionada; no se asume una zona.')
            for k, estrato in enumerate(estratos[:M.MAX_ESTRATOS_POR_CALICATA]):
                pares.append((M.COL_ESTRATO_BD_PR[k][0], estrato.get('cota_inicial')))
                pares.append((M.COL_ESTRATO_BD_PR[k][1], estrato.get('cota_final')))
                pares.append((M.COL_ESTRATO_BD_PR[k][2], estrato.get('descripcion') or estrato.get('nombre')))
            for col, valor in pares:
                if valor is not None and not bd_pr.tiene_formula(col, fila):
                    escrituras += bd_pr.escribir(col, fila, valor)
            fila += 1
        n_calicatas = fila - M.FILA_BD_PR
        # La plantilla original sólo contenía 15 filas de calicatas. Materializar
        # fórmulas/formatos hasta el alcance real y enlazar el perfil interno.
        for nombre,source in [('BD_PR','BD_PR'),('BD_PR_PE','BD_PR')]:
            h=hojas[nombre]
            # Actualizar todo el bloque preexistente A2:AA16 en ambos libros;
            # si hay menos de 15 calicatas, el perfil conservaba fórmulas
            # históricas de TRAMO!J1 en sus filas sin muestra.
            for row in range(2,max(16,n_calicatas+1)+1):
                for col in range(1,28):
                    style=h.estilos.get((col,2))
                    if style is not None:
                        if (col,row) not in h.celdas:h.escribir(col,row,'')
                        h.celdas[(col,row)].set('s',style)
                    if nombre.endswith('_PE'):
                        ref=numero_a_col(col)+str(row)
                        h.escribir_formula(ref,f'IF(BD_PR!{ref}="","",BD_PR!{ref})')
                if nombre=='BD_PR':
                    for col,formula in [(16,f'IF(OR(L{row}=2,L{row}=3),N{row},"")'),(19,f'IF(L{row}=3,Q{row},"")')]:
                        # No sustituir límites capturados explícitamente.
                        if h.tiene_formula(col,row) or h.valor(col,row) in (None,''):
                            h.escribir_formula(numero_a_col(col)+str(row),formula)
            # Las 15 filas A2:A16 del baseline MTC llevan una fórmula fija
            # TRAMO!$J$1&(1000000+Dfila). Tras limpiar constantes, una fila
            # sin calicata seguía generando una clave ficticia ("1000000").
            # No dejar esas fórmulas heredadas en las filas vacías, ni en el
            # espejo del perfil; ambas deben quedar sin código de muestra.
            for row in range(n_calicatas+2,17):
                if nombre=='BD_PR':
                    h.escribir_formula(f'A{row}',f'IF(D{row}="","",TRAMO!$A$2&(1000000+D{row}))')
                else:
                    h.escribir_formula(f'A{row}',f'IF(BD_PR!A{row}="","",BD_PR!A{row})')
            dimension=h.root.find('m:dimension',h.ns)
            if dimension is not None:dimension.set('ref',f'A1:AA{max(16,n_calicatas+1)}')
        if 'TRAMO_PE' in hojas:
            for row in fila_tramo.values():
                for col in range(1,10):
                    ref=numero_a_col(col)+str(row)
                    hojas['TRAMO_PE'].escribir_formula(ref,f'IF(TRAMO!{ref}="","",TRAMO!{ref})')
        # Ampliar únicamente tablas de búsqueda de calicatas, no rangos de
        # otras familias ni los gráficos originales.
        import re
        limite=max(18,n_calicatas+1)
        pattern=re.compile(r"((?:'BD_PR(?:_PE)?'|BD_PR(?:_PE)?)!\$A\$2:\$[A-Z]+\$)(16|18)(?!\d)")
        for h in hojas.values():
            for key in list(h.formulas):
                node=h.celdas[key].find('m:f',h.ns)
                if node is not None and node.text:
                    node.text=pattern.sub(lambda match:match.group(1)+str(limite),node.text)

        # --- BD_ENS -----------------------------------------------------------
        bd_ens = hojas['BD_ENS']
        tipos_por_calicata = {}
        for ensayo in ensayos:
            if ensayo['id'] in variantes_no_verificadas: continue
            if ensayo['id'] in historicos:
                continue
            parent = ensayo.get('calicata', {}).get('parent_type')
            if parent in (None, 'progresiva'):
                tipos_por_calicata.setdefault(ensayo['calicata']['id'], set()).add(ensayo.get('config_key'))
        fila = M.FILA_BD_ENS
        for registro in calicatas_validas:
            source_row=fila-1
            for col,source_col in [(1,'A'),(4,'D'),(5,'E'),(6,'F'),(7,'L')]:
                ref=numero_a_col(col)+str(fila)
                bd_ens.escribir_formula(ref,f'IF(BD_PR!{source_col}{source_row}="","",BD_PR!{source_col}{source_row})')
                style=bd_ens.estilos.get((col,M.FILA_BD_ENS))
                if style is not None:bd_ens.celdas[(col,fila)].set('s',style)
            tipos = {t for t in tipos_por_calicata.get(registro['calicata']['id'], set()) if t}
            for config_key, col in M.COL_BD_ENS.items():
                if config_key in tipos and not bd_ens.tiene_formula(col, fila):
                    escrituras += bd_ens.escribir(col, fila, 'X')
            fila += 1

        # --- BD_ + hojas de ensayo --------------------------------------------
        bd_ = hojas['BD_']
        codigos = []
        proctor_por_muestra={}
        fila = M.FILA_BD_
        for ensayo in ensayos:
            if ensayo['id'] in variantes_no_verificadas:
                avisos.add(f'Ensayo {ensayo["id"]} omitido: {variantes_no_verificadas[ensayo["id"]]}')
                tipos_pendientes.add(variantes_no_verificadas[ensayo['id']].split(':',1)[0])
                omitidos+=1
                continue
            if ensayo['id'] in historicos:
                omitidos+=1
                continue
            config_key = ensayo.get('config_key')
            parent = ensayo.get('calicata', {}).get('parent_type')
            if parent not in (None, 'progresiva'):
                avisos.add(f'ensayo {ensayo["id"]} ({config_key}) omitido: pertenece a {parent}')
                omitidos+=1
                continue
            if config_key in M.PENDIENTES:
                avisos.add(f'ensayo {ensayo["id"]} ({config_key}) pendiente en el maestro: '
                           f'{M.PENDIENTES[config_key]}')
                tipos_pendientes.add(config_key)
                omitidos+=1
                continue
            if config_key not in M.MAPEO_ENSAYOS and config_key not in M.ANEXOS and config_key not in M.ANEXOS_VARIANTES and config_key not in M.ANEXOS_PROCTOR:
                tipos_pendientes.add(str(config_key))
                avisos.add(f'ensayo {ensayo["id"]}: tipo {config_key} sin integración verificada')
                omitidos+=1
                continue
            if fila > M.MAX_FILA_ENSAYO + M.FILA_BD_:
                avisos.add('BD_: límite de filas del maestro alcanzado')
                break
            calicata = ensayo['calicata']
            registro = next((r for r in calicatas_validas
                             if r['calicata']['id'] == calicata['id']), None)
            if registro is None:
                avisos.add(f'ensayo {ensayo["id"]} omitido: calicata fuera del alcance')
                omitidos+=1
                continue
            estratos = estratos_por_calicata[calicata['id']]
            n_estrato = next((i + 1 for i, e in enumerate(estratos)
                              if e['id'] == ensayo['estrato']['id']), None)
            if n_estrato is None or n_estrato > 9:
                avisos.add(f'ensayo {ensayo["id"]} omitido: estrato sin posición válida')
                omitidos+=1
                continue
            prefijo = prefijos[registro['tramo']['id']]
            codigo = M.codigo_calicata(prefijo, calicata['id']) + str(n_estrato)
            ensayo['_codigo_mtc']=codigo
            ensayo['_destino_mtc']='BD_ / '+str(config_key)
            key=(calicata['id'],ensayo['estrato']['id'])
            if config_key=='proctor' and key in proctor_por_muestra:
                ensayo['config_key']='proctor_independiente'
                ensayo['_destino_mtc']='Proctor '+str(ensayo['id'])
                integrated_records.append(ensayo)
                integrados+=1
                avisos.add(f'Ensayo Proctor {ensayo["id"]}: identificador independiente en misma muestra; informe propio {ensayo["_destino_mtc"]}, sin combinar entradas con ensayo {proctor_por_muestra[key]}.')
                continue
            if config_key=='proctor': proctor_por_muestra[key]=ensayo['id']
            if key not in fila_muestra: fila_muestra[key]=M.FILA_BD_+len(fila_muestra)
            fila=fila_muestra[key]
            for col, valor in [(1, codigo),
                               (M.COL_BD_['nombre'], calicata.get('codigo') or calicata.get('nombre')),
                               (M.COL_BD_['lado'], calicata.get('lado')),
                               (M.COL_BD_['descripcion'], calicata.get('descripcion')),
                               (M.COL_BD_['n_estratos'], len(estratos)),
                               (M.COL_BD_['estrato'], n_estrato)]:
                if valor is not None and not bd_.tiene_formula(col, fila):
                    escrituras += bd_.escribir(col, fila, valor)
            if codigo not in codigos: codigos.append(codigo)
            for celda_mapa in M.MAPEO_ENSAYOS.get(config_key, []):
                hoja_ensayo = hojas[celda_mapa['hoja']]
                val = buscar_valor(ensayo.get('datos_ensayo') or {}, celda_mapa, avisos, config_key)
                if val is not None:
                    num = valor_numerico(val, celda_mapa['campo'])
                    if num is not None and not hoja_ensayo.tiene_formula(celda_mapa['columna'], fila):
                        escrituras += hoja_ensayo.escribir(celda_mapa['columna'], fila, num)
            if config_key=='proctor':
                volumen=PD.volumen_medido(ensayo.get('datos_ensayo') or {},resolver,valor_numerico)
                if volumen is not None:
                    hojas['PR_DE_BD'].formulas.discard((17,fila))
                    escrituras+=hojas['PR_DE_BD'].escribir(17,fila,volumen)
                else:
                    hojas['PR_DE_BD'].escribir_formula(f'Q{fila}',f'IF(AND(ISNUMBER(O{fila}),ISNUMBER(P{fila}),O{fila}>0,P{fila}>0),ROUND(PI()*O{fila}^2*P{fila}/4,1),"")')
            integrados+=1
            integrated_records.append(ensayo)
        n_ensayos = integrados

        # Parámetros CBR por muestra, no constantes globales del proyecto de
        # referencia. Los resultados siguen siendo fórmulas del formato MTC.
        cbr=hojas['F_CBR']
        for ref,col in [('U58',78),('D48',79),('N21',80),('V49',81),('V50',82)]:
            cbr.escribir_formula(ref,f'IFERROR(VLOOKUP($C$2,CBR_BD!$A$3:$CM${max(36,len(fila_muestra)+2)},{col},FALSE),"")')
        cbr.formulas.discard(parsear_coord('U59'))
        cbr.escribir(*parsear_coord('U59'),0)
        for i,(dial,expansion,out) in enumerate([('F','G','H'),('I','J','K'),('L','M','N')]):
            for row in range(41,46):
                cbr.escribir_formula(f'{out}{row}',f'IF(AND(ISNUMBER({dial}{row}),ISNUMBER($N$21),$N$21>0),{dial}{row}/25.4/$N$21*100,"")')
        # Corregir referencia histórica rota a cápsulas Proctor; la tabla
        # real y sus índices están confirmados por E30..K32.
        for ref,col in [('E29',6),('G29',10),('I29',14),('K29',18)]:
            hojas['F_PR'].escribir_formula(ref,f'IFERROR(VLOOKUP($C$2,PR_HU_BD!$A$3:$U${max(36,len(fila_muestra)+2)},{col},FALSE),"")')

        # --- Res: selección inicial y lista de códigos -------------------------
        if codigos:
            res = hojas['Res']
            res.limpiar_constantes(1,20,20)
            if not res.tiene_formula(3, 12):
                escrituras += res.escribir(3, 12, codigos[0])
            for i, codigo in enumerate(codigos, start=1):
                if not res.tiene_formula(20, i):
                    escrituras += res.escribir(20, i, codigo)

        # --- Serializar y reempaquetar ----------------------------------------
        for hoja in hojas.values(): hoja.invalidar_cache()
        additions=agregar_anexos(zip_entrada,rutas,hojas,integrated_records,meta,avisos)
        xml_nuevos = {rutas[nombre]: hoja.serializar() for nombre, hoja in hojas.items()
                      if nombre in rutas}

        with zipfile.ZipFile(salida_path, 'w', zipfile.ZIP_DEFLATED) as salida:
            for item in zip_entrada.infolist():
                datos_item = zip_entrada.read(item.filename)
                if item.filename in additions:
                    datos_item = additions[item.filename]
                elif item.filename in xml_nuevos:
                    datos_item = xml_nuevos[item.filename]
                salida.writestr(item, datos_item)
            for name,part in additions.items():
                if name not in zip_entrada.namelist(): salida.writestr(name,part)

    print(json.dumps({'ok': True, 'tramos': len(prefijos), 'calicatas': n_calicatas,
                      'ensayos': n_ensayos, 'escrituras': escrituras,
                      'filas_muestras':len(fila_muestra),'integrados':integrados,
                      'omitidos':omitidos,'tipos_pendientes':sorted(tipos_pendientes),
                      'total_avisos':len(avisos.lista),'avisos': avisos.lista[:60]}, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description='Inyecta datos del Geoportal en el maestro MTC')
    ap.add_argument('--payload', required=True)
    ap.add_argument('--output', required=True)
    ap.add_argument('--plantilla', default=str(PLANTILLA_DEFAULT))
    args = ap.parse_args()
    if not Path(args.plantilla).is_file():
        print(f'ERROR: no existe la plantilla {args.plantilla}', file=sys.stderr)
        sys.exit(2)
    generar(args.payload, args.plantilla, args.output)


if __name__ == '__main__':
    main()
