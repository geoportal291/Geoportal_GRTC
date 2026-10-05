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
from datetime import datetime
from pathlib import Path

from lxml import etree as LET

sys.path.insert(0, str(Path(__file__).resolve().parent))
import maestro_mapeo as M

RAIZ = Path(__file__).resolve().parents[2]
PLANTILLA_DEFAULT = RAIZ / 'backend' / 'templates' / 'maestro_integrado.xlsm'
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
            if texto.startswith('='):
                return False
            c.set('t', 'inlineStr')
            is_el = LET.SubElement(c, f'{{{NS_MAIN}}}is')
            t = LET.SubElement(is_el, f'{{{NS_MAIN}}}t')
            t.text = texto
            t.tail = None
        return True

    def serializar(self):
        padre = self.sheet_data
        for fila in sorted(self.filas):
            row = self.filas[fila]
            if row.getparent() is padre:
                padre.remove(row)
            padre.append(row)
            row[:] = sorted(row, key=lambda c: parsear_coord(c.get('r'))[0])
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
    for parte in ruta.split('.'):
        if isinstance(actual, dict) and parte in actual:
            actual = actual[parte]
        else:
            return None
    return actual


CAMPOS_TEXTO = re.compile(r'codigo|nro|molde|gradacion|nombre|lado', re.I)


def valor_numerico(val, campo=''):
    """Los identificadores (códigos de cápsula, molde, gradación) permanecen
    como texto aunque parezcan números; el resto se normaliza a float."""
    if isinstance(val, bool) or val is None or val == '':
        return None
    if isinstance(val, (int, float)):
        return val
    if CAMPOS_TEXTO.search(campo or ''):
        return str(val)
    try:
        return float(str(val).replace(',', '.'))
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

    estratos_por_calicata = {r['calicata']['id']: r.get('estratos') or [] for r in calicatas}
    prefijos = {}
    for registro in calicatas:
        id_tramo = registro.get('tramo', {}).get('id')
        if id_tramo is not None and id_tramo not in prefijos:
            prefijos[id_tramo] = M.prefijo_tramo(registro.get('tramo'))
    proyecto = meta.get('proyecto') or {}

    escrituras = 0
    with zipfile.ZipFile(plantilla_path) as zip_entrada:
        rutas = ruta_hojas(zip_entrada)
        hojas = {nombre: HojaXML(zip_entrada.read(ruta), nombre)
                 for nombre, ruta in rutas.items()}

        # --- TRAMO -----------------------------------------------------------
        tramo = hojas['TRAMO']
        fila = 2
        for id_tramo, prefijo in sorted(prefijos.items(), key=lambda kv: str(kv[0])):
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
            calicatas_validas.append(registro)
            estratos = estratos_por_calicata[calicata['id']]
            if len(estratos) > M.MAX_ESTRATOS_POR_CALICATA:
                avisos.add(f'calicata {calicata.get("codigo")}: excede '
                           f'{M.MAX_ESTRATOS_POR_CALICATA} estratos')
            if fila > M.MAX_FILA_CALICATA + M.FILA_BD_PR:
                avisos.add('BD_PR: límite de filas del maestro alcanzado')
                break
            prefijo = prefijos[registro['tramo']['id']]
            fecha = M.fecha_a_datetime(calicata.get('fecha_ejecucion'))
            pares = [(M.COL_BD_PR['fecha'], fecha),
                     (M.COL_BD_PR['numeral'], f'C - {fila - M.FILA_BD_PR + 1:02d}'),
                     (M.COL_BD_PR['progresiva_id'], calicata['id']),
                     (M.COL_BD_PR['nombre'], calicata.get('codigo') or calicata.get('nombre')),
                     (M.COL_BD_PR['lado'], calicata.get('lado')),
                     (M.COL_BD_PR['descripcion'], calicata.get('descripcion')),
                     (M.COL_BD_PR['este'], calicata.get('coordenada_este')),
                     (M.COL_BD_PR['norte'], calicata.get('coordenada_norte')),
                     (M.COL_BD_PR['zona'], M.ZONA_UTM_DEFAULT),
                     (M.COL_BD_PR['n_estratos'], len(estratos))]
            for k, estrato in enumerate(estratos[:M.MAX_ESTRATOS_POR_CALICATA]):
                pares.append((M.COL_ESTRATO_BD_PR[k][0], estrato.get('cota_inicial')))
                pares.append((M.COL_ESTRATO_BD_PR[k][1], estrato.get('cota_final')))
                pares.append((M.COL_ESTRATO_BD_PR[k][2], estrato.get('descripcion') or estrato.get('nombre')))
            for col, valor in pares:
                if valor is not None and not bd_pr.tiene_formula(col, fila):
                    escrituras += bd_pr.escribir(col, fila, valor)
            fila += 1
        n_calicatas = fila - M.FILA_BD_PR

        # --- BD_ENS -----------------------------------------------------------
        bd_ens = hojas['BD_ENS']
        tipos_por_calicata = {}
        for ensayo in ensayos:
            parent = ensayo.get('calicata', {}).get('parent_type')
            if parent in (None, 'progresiva'):
                tipos_por_calicata.setdefault(ensayo['calicata']['id'], set()).add(ensayo.get('config_key'))
        fila = M.FILA_BD_ENS
        for registro in calicatas_validas:
            tipos = {t for t in tipos_por_calicata.get(registro['calicata']['id'], set()) if t}
            for config_key, col in M.COL_BD_ENS.items():
                if config_key in tipos and not bd_ens.tiene_formula(col, fila):
                    escrituras += bd_ens.escribir(col, fila, 'X')
            fila += 1

        # --- BD_ + hojas de ensayo --------------------------------------------
        bd_ = hojas['BD_']
        codigos = []
        fila = M.FILA_BD_
        for ensayo in ensayos:
            config_key = ensayo.get('config_key')
            parent = ensayo.get('calicata', {}).get('parent_type')
            if parent not in (None, 'progresiva'):
                avisos.add(f'ensayo {ensayo["id"]} ({config_key}) omitido: pertenece a {parent}')
                continue
            if config_key in M.PENDIENTES:
                avisos.add(f'ensayo {ensayo["id"]} ({config_key}) pendiente en el maestro: '
                           f'{M.PENDIENTES[config_key]}')
            if fila > M.MAX_FILA_ENSAYO + M.FILA_BD_:
                avisos.add('BD_: límite de filas del maestro alcanzado')
                break
            calicata = ensayo['calicata']
            registro = next((r for r in calicatas_validas
                             if r['calicata']['id'] == calicata['id']), None)
            if registro is None:
                avisos.add(f'ensayo {ensayo["id"]} omitido: calicata fuera del alcance')
                continue
            estratos = estratos_por_calicata[calicata['id']]
            n_estrato = next((i + 1 for i, e in enumerate(estratos)
                              if e['id'] == ensayo['estrato']['id']), None)
            if n_estrato is None or n_estrato > 9:
                avisos.add(f'ensayo {ensayo["id"]} omitido: estrato sin posición válida')
                continue
            prefijo = prefijos[registro['tramo']['id']]
            codigo = M.codigo_calicata(prefijo, calicata['id']) + str(n_estrato)
            for col, valor in [(1, codigo),
                               (M.COL_BD_['nombre'], calicata.get('codigo') or calicata.get('nombre')),
                               (M.COL_BD_['lado'], calicata.get('lado')),
                               (M.COL_BD_['descripcion'], calicata.get('descripcion')),
                               (M.COL_BD_['n_estratos'], len(estratos)),
                               (M.COL_BD_['estrato'], n_estrato)]:
                if valor is not None and not bd_.tiene_formula(col, fila):
                    escrituras += bd_.escribir(col, fila, valor)
            codigos.append(codigo)
            for celda_mapa in M.MAPEO_ENSAYOS.get(config_key, []):
                hoja_ensayo = hojas[celda_mapa['hoja']]
                val = buscar_valor(ensayo.get('datos_ensayo') or {}, celda_mapa, avisos, config_key)
                if val is not None:
                    num = valor_numerico(val, celda_mapa['campo'])
                    if num is not None and not hoja_ensayo.tiene_formula(celda_mapa['columna'], fila):
                        escrituras += hoja_ensayo.escribir(celda_mapa['columna'], fila, num)
            fila += 1
        n_ensayos = fila - M.FILA_BD_

        # --- Res: selección inicial y lista de códigos -------------------------
        if codigos:
            res = hojas['Res']
            if not res.tiene_formula(3, 12):
                escrituras += res.escribir(3, 12, codigos[0])
            for i, codigo in enumerate(codigos, start=1):
                if i > 60:
                    avisos.add('Res: lista de códigos truncada a 60')
                    break
                if not res.tiene_formula(20, i):
                    escrituras += res.escribir(20, i, codigo)

        # --- Serializar y reempaquetar ----------------------------------------
        xml_nuevos = {rutas[nombre]: hoja.serializar() for nombre, hoja in hojas.items()
                      if nombre in rutas}
        wb_xml = activar_recalculo(zip_entrada, 'xl/workbook.xml', zip_entrada.read('xl/workbook.xml'))

        with zipfile.ZipFile(salida_path, 'w', zipfile.ZIP_DEFLATED) as salida:
            for item in zip_entrada.infolist():
                datos_item = zip_entrada.read(item.filename)
                if item.filename == 'xl/workbook.xml':
                    datos_item = wb_xml
                elif item.filename in xml_nuevos:
                    datos_item = xml_nuevos[item.filename]
                salida.writestr(item, datos_item)

    print(json.dumps({'ok': True, 'tramos': len(prefijos), 'calicatas': n_calicatas,
                      'ensayos': n_ensayos, 'escrituras': escrituras,
                      'avisos': avisos.lista[:60]}, ensure_ascii=False))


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
