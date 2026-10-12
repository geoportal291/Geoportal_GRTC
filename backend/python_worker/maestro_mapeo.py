# -*- coding: utf-8 -*-
"""Contrato de mapeo datos-Geoportal -> hojas BD del maestro MTC.

El servicio Node (maestroSuelosService.js) pagina calicatas y ensayos a un
payload NDJSON; excel_maestro.py aplica ESTE módulo para escribir los valores
en las hojas originales. Regla general: solo se escriben celdas SIN fórmula —
las columnas de fórmula del maestro (códigos derivados, progresiva, calicata,
estrato, resultados) ya encadenan desde BD_/BD_PR/TRAMO.

Clave universal: código de ensayo de 13 caracteres =
  PREFIJO_TRAMO (5: "CU"+3 dígitos) + str(1000000+id_calicata) (6) + dígito estrato (1).
"""
from datetime import date, datetime

MAX_ESTRATOS_POR_CALICATA = 5
MAX_FILA_ENSAYO = 1000          # filas pre-formateadas del maestro original
MAX_FILA_CALICATA = 1000

FILA_BD_PR = 2                  # primera fila de datos
FILA_BD_ENS = 3
FILA_BD_ = 3
FILA_ENSAYOS = 3

# BD_PR: CODIGO(fórmula) FECHA # progresiva nombre lado descripcion este norte zona estado n°est
COL_BD_PR = {'fecha': 2, 'numeral': 3, 'progresiva_id': 4, 'nombre': 5, 'lado': 6,
             'descripcion': 7, 'este': 8, 'norte': 9, 'zona': 10, 'n_estratos': 12}
# Estrato k (0-based): (col_ini, col_fin, col_desc); col_ini 16/19/22/25 son
# fórmulas encadenadas en filas pre-rellenadas: se respetan si ya traen fórmula.
COL_ESTRATO_BD_PR = [(13, 14, 15), (16, 17, 18), (19, 20, 21), (22, 23, 24), (25, 26, 27)]
# BD_ENS: X en GR/LA/HU/PR/CBR (H..L)
COL_BD_ENS = {'granulometria': 8, 'limites': 9, 'humedad': 10, 'proctor': 11, 'cbr': 12}
# BD_ (índice maestro, código en A como VALOR)
COL_BD_ = {'nombre': 2, 'lado': 3, 'descripcion': 4, 'n_estratos': 5, 'estrato': 6}

MALLAS = ['malla_3p', 'malla_2p5', 'malla_2p', 'malla_1p5', 'malla_1p',
          'malla_3p4', 'malla_1p2', 'malla_3p8', 'malla_1p4', 'malla_04',
          'malla_08', 'malla_10', 'malla_16', 'malla_20', 'malla_30',
          'malla_40', 'malla_50', 'malla_60', 'malla_100', 'malla_140', 'malla_200']


def prefijo_tramo(tramo):
    """Prefijo real exigido por fórmulas de longitud fija del formato MTC."""
    codigo = str((tramo or {}).get('codigo') or '')
    m = re_buscar(codigo)
    if m:
        return 'CU' + m
    raise ValueError('El tramo necesita código CU real para construir el índice MTC; no se fabrica a partir de su id.')


def re_buscar(codigo):
    import re
    m = re.search(r'CU[-\s]?(\d{1,3})', codigo, re.I)
    return m.group(1).zfill(3) if m else None


def codigo_calicata(prefijo, id_calicata):
    return f'{prefijo}{1000000 + int(id_calicata)}'


def fecha_a_datetime(valor):
    if isinstance(valor, datetime):
        return valor
    if isinstance(valor, date):
        return datetime(valor.year, valor.month, valor.day)
    texto = str(valor)[:19]
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d', '%d/%m/%Y'):
        try:
            return datetime.strptime(texto, fmt)
        except ValueError:
            continue
    return None


def _celda(hoja, columna, tabla, campo):
    return {'hoja': hoja, 'columna': columna, 'tabla': tabla, 'campo': campo}


def _serie(hoja, col_base, paso, n, tabla_prefix, campos, base=1):
    """n bloques contiguos de `len(campos)` columnas: tabla .m{n} . campo.
    base=1 para tablas del formulario 1-based (proctor, picnómetros, humedades);
    base=0 para límites (limite_liquido.m0/m1/m2 como en el builder web)."""
    salida = []
    for i in range(n):
        nombre = tabla_prefix.format(n=i + base)
        for j, campo in enumerate(campos):
            salida.append(_celda(hoja, col_base + i * paso + j, nombre, campo))
    return salida


def _tabla_indexada(hoja, col_base, tabla_base, campo, claves):
    """Columnas contiguas: tabla.{clave}.campo para cada clave de la lista."""
    return [_celda(hoja, col_base + i, f'{tabla_base}.{clave}', campo)
            for i, clave in enumerate(claves)]


MAPEO_ENSAYOS = {
    'granulometria': (
        [_celda('GR_DB', 6, 'general_fields', 'peso_total'),
         _celda('GR_DB', 7, 'general_fields', 'peso_fraccion_fina'),
         _celda('GR_DB', 8, 'general_fields', 'gradacion')]
        + _tabla_indexada('GR_DB', 9, 'granulometria', 'retenido', MALLAS)),
    'limites': (
        _serie('LL_DB', 6, 5, 3, 'limite_liquido.m{n}',
               ['golpes', 'codigo', 'tara', 'humedo', 'seco'], base=0)
        + _serie('LL_DB', 21, 4, 2, 'limite_plastico.m{n}',
                 ['codigo', 'tara', 'humedo', 'seco'], base=0)
        + _serie('HUM_DB',6,4,2,'humedad_natural.{n}',
                 ['codigo','tara','humedo','seco'],base=1)),
    'humedad': (
        _serie('HUM_DB', 6, 4, 2, 'humedades.m{n}',
               ['codigo', 'peso_capsula', 'capsula_suelo_humedo', 'capsula_suelo_seco'])),
    'proctor': (
        [_celda('PR_DE_BD', 6, 'general_fields', 'codigo_molde'),
         _celda('PR_DE_BD', 15, 'general_fields', 'diametro_cm'),
         _celda('PR_DE_BD', 16, 'general_fields', 'altura_cm')]
        + _serie('PR_DE_BD', 7, 2, 4, 'datos_ensayo.m{n}',
                 ['masa_molde', 'masa_suelo_humedo_molde'])
        + _serie('PR_HU_BD', 6, 4, 4, 'calculo_humedad.m{n}',
                 ['capsula_nro', 'masa_capsula', 'masa_capsula_suelo_humedo',
                  'masa_capsula_suelo_seco'])),
    'gravedad_especifica': _serie('Ge_DB', 5, 4, 2, 'picnometros.m{n}',
                                  ['masa_contenedor', 'masa_contenedor_muestra',
                                   'masa_picnometro_agua_muestra', 'temperatura']),
}

# Índices confirmados por las fórmulas VLOOKUP del F_CBR original (los
# encabezados CBR_BD contienen coordenadas de una revisión antigua).
# Cada molde ocupa 23 columnas: geometría, compactación/cápsula, absorción,
# 5 lecturas de expansión y 9 lecturas de penetración.
MAPEO_ENSAYOS['cbr'] = []
for molde, base in [('m1',6),('m2',29),('m3',52)]:
    campos = [
        ('datos_molde', 'altura_cm'), ('datos_molde', 'diametro_cm'),
        ('compactacion', 'peso_molde_muestra_compacta'), ('compactacion','peso_molde'),
        ('capsulas','codigo_capsula'), ('capsulas','peso_capsula'),
        ('capsulas','capsula_suelo_humedo'), ('capsulas','capsula_suelo_seco'),
        ('absorcion','peso_despues_inmersion')]
    MAPEO_ENSAYOS['cbr'] += [_celda('CBR_BD',base+i,f'{tabla}.{molde}',campo)
                             for i,(tabla,campo) in enumerate(campos)]
    MAPEO_ENSAYOS['cbr'] += [_celda('CBR_BD',base+9+i,f'expansion.h{hora}',f'{molde}_mm')
                             for i,hora in enumerate([0,24,48,72,96])]
    MAPEO_ENSAYOS['cbr'] += [_celda('CBR_BD',base+14+i,f'penetracion.p{i+1}',f'{molde}_dial')
                             for i in range(9)]
    MAPEO_ENSAYOS['cbr'].append(_celda('CBR_BD',75+int(molde[-1])-1,f'datos_molde.{molde}','codigo_molde'))
MAPEO_ENSAYOS['cbr'] += [_celda('CBR_BD',78+i,'general_fields',key) for i,key in enumerate([
    'constante_anillo','area_piston_cm2','altura_disco_esp_pulg','carga_patron_01','carga_patron_02'])]

# Hojas de formato completas con fórmulas vivas tomadas de los informes
# institucionales existentes; se copia una hoja por ensayo al maestro.
ANEXOS = {
    'cono_arena': ('_TPL_CONO','informe_cono_arena.xlsm','Cono'),
    'lwd': ('_TPL_LWD','informe_lwd.xlsm','LWD'),
    'equivalente_arena': ('_TPL_EA','informe_equivalente_arena.xlsm','EA'),
    'abrasion': ('_TPL_ABR','informe_abrasion.xlsm','Abrasión'),
}

# Alias de tablas/campos probados en orden si la ruta principal no existe
# (la nomenclatura exacta del ensayo 'humedad' standalone no está sembrada en
# migraciones; el primer run real la revela vía aviso).
ALIAS_TABLA = {
    'humedades': ['capsulas', 'humedad_natural', 'humedad'],
    'limite_liquido': [], 'limite_plastico': [], 'granulometria': [],
    'datos_ensayo': [], 'calculo_humedad': [], 'picnometros': [],
}
ALIAS_CAMPO = {
    'peso_capsula': ['tara', 'masa_capsula', 'peso_de_capsula'],
    'capsula_suelo_humedo': ['humedo', 'masa_capsula_suelo_humedo'],
    'capsula_suelo_seco': ['seco', 'masa_capsula_suelo_seco'],
    'codigo': ['codigo_capsula', 'capsula_nro', 'codigo_capsula_nro'],
}

# Ensayos sin hoja destino en el maestro original (informe individual aparte)
PENDIENTES = {
    'cbr_anillo': 'hoja Cbr (ANILLO) sin BD mapeada',
    'cbr_inalterado': 'hoja Cbr(inalterado) sin BD mapeada',
    'proctor_abc': 'variante sin BD propia en el maestro',
}

ANEXOS_VARIANTES = {'cbrvar_anillo': ('Cbr (ANILLO)', None, 'CBR Anillo'),
                   'cbrvar_inalterada': ('Cbr(inalterado)', None, 'CBR Inalterado'),
                   'cbrvar_a25': ('Cbr_A25', None, 'CBR A25')}

# Proctor A/B/C se presenta en una ficha independiente con cálculos vivos:
# F_PR original carece de selector de método y no debe simular un ABC.
ANEXOS_PROCTOR = {'proctorvar_abc': (None, None, 'Proctor ABC')}
