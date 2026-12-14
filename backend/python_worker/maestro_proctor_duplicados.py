"""Ensayos Proctor independientes en una misma muestra, sin mezclar entradas."""
import re
from lxml import etree as LET


def clave_version(ensayo):
    # Sin identificador conservamos la selección histórica del contrato antiguo.
    identificador = (str(ensayo.get('identificador') or '').strip()
                     if ensayo.get('config_key') == 'proctor' else '')
    return (ensayo['calicata']['id'], ensayo.get('estrato', {}).get('id'),
            ensayo.get('config_key'), identificador)


def volumen_medido(datos, resolver, valor_numerico):
    for ruta in ('general_fields.volumen_cm3', 'general_fields.volumen_molde',
                 'tables.general_fields.volumen_cm3', 'tables.general_fields.volumen_molde'):
        valor = valor_numerico(resolver(datos, ruta))
        if isinstance(valor, (int, float)) and valor > 0:
            return valor
    return None


def poblar_anexo(hoja, ensayo, mapeo, buscar_valor, resolver, valor_numerico,
                 fecha_a_datetime, avisos, parsear_coord, numero_a_col):
    """F_PR nativa con tablas privadas locales, fórmula y curva originales.

    Las columnas AA:BM no se imprimen. Los valores propios nunca buscan la
    primera coincidencia de una muestra que contiene otro Proctor.
    """
    datos = ensayo.get('datos_ensayo') or {}
    codigo = ensayo['_codigo_mtc']
    for fila in (3, 5):
        hoja.escribir(27, fila, codigo)
        fecha = fecha_a_datetime(ensayo.get('fecha'))
        if fecha is not None:
            hoja.escribir(28, fila, fecha)
    for celda in mapeo:
        valor = buscar_valor(datos, celda, avisos, 'proctor')
        valor = valor_numerico(valor, celda['campo'])
        if valor is not None:
            hoja.escribir(26 + celda['columna'],
                          3 if celda['hoja'] == 'PR_DE_BD' else 5, valor)
    volumen = volumen_medido(datos, resolver, valor_numerico)
    if volumen is not None:
        hoja.escribir(43, 3, volumen)  # Q de PR_DE_BD desplazada a AQ.
    else:
        hoja.escribir_formula('AQ3', 'IF(AND(ISNUMBER(AO3),ISNUMBER(AP3),AO3>0,AP3>0),ROUND(PI()*AO3^2*AP3/4,1),"")')
    # Es un clon de hoja sin módulo VBA propio; no duplicar controles que
    # ejecutarían el código de F_PR sobre una selección distinta.
    for tag in ('legacyDrawing', 'legacyDrawingHF', 'controls', 'oleObjects'):
        for element in hoja.root.findall('m:' + tag, hoja.ns):
            hoja.root.remove(element)
    hoja.formulas.discard(parsear_coord('C2'))
    hoja.escribir(*parsear_coord('C2'), codigo)
    for col,valor in [(7,'Ensayo'),(8,ensayo['id']),(9,'Identif.'),
                      (10,str(ensayo.get('identificador') or ''))]:
        hoja.escribir(col,2,valor)
    for coord in list(hoja.formulas):
        node = hoja.celdas[coord].find('m:f', hoja.ns)
        if node is None or not node.text:
            continue
        node.text = re.sub(r"(?:'PR_DE_BD'|PR_DE_BD)!\$A\$3:\$[A-Z]+\$\d+", '$AA$3:$BM$3', node.text)
        node.text = re.sub(r"(?:'PR_HU_BD'|PR_HU_BD)!\$A\$3:\$[A-Z]+\$\d+", '$AA$5:$AU$5', node.text)
    for ref, columna in [('E29', 6), ('G29', 10), ('I29', 14), ('K29', 18)]:
        hoja.escribir_formula(ref, f'IFERROR(VLOOKUP($C$2,$AA$5:$AU$5,{columna},FALSE),"")')
    # GePU_FORM depende de la selección global, no del ensayo de este clon.
    hoja.formulas.discard(parsear_coord('C66'))
    hoja.escribir(*parsear_coord('C66'), '')
    hoja.escribir(1, 72, 'Ensayo independiente: ' + str(ensayo['id'])
                  + '. Identificador: ' + str(ensayo.get('identificador') or ''))
    cols=hoja.root.find('m:cols',hoja.ns)
    if cols is None:
        cols=LET.Element(f'{{{hoja.ns["m"]}}}cols')
        hoja.root.insert(list(hoja.root).index(hoja.sheet_data),cols)
    for col in list(cols):
        if int(col.get('min','1'))>=27: cols.remove(col)
        elif int(col.get('max','1'))>=27: col.set('max','26')
    LET.SubElement(cols,f'{{{hoja.ns["m"]}}}col',min='27',max='65',hidden='1',width='12',customWidth='1')
    return [('datos.' + c['tabla'] + '.' + c['campo'],
             numero_a_col(26 + c['columna']) + str(3 if c['hoja'] == 'PR_DE_BD' else 5))
            for c in mapeo]
