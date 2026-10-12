# -*- coding: utf-8 -*-
"""Ficha auxiliar Proctor ABC del maestro: contrato estricto, sin datos supuestos.

El formato F_PR del libro histórico no tiene un campo para el procedimiento
A/B/C. Esta ficha independiente conserva las mediciones y fórmulas vivas sin
afirmar que la disposición editorial sea la misma del F_PR institucional.
"""
import math

# Contrato PROVISIONAL de cálculo; la aceptación institucional del algoritmo
# y la ficha individual publicada permanecen pendientes.
VERSION = 'ABC-MTC-E115-malla201-P0'


def _numero(valor):
    if isinstance(valor, bool) or valor is None or str(valor).strip() == '':
        return None
    try:
        n = float(valor)
        return n if math.isfinite(n) else None
    except (ValueError, TypeError):
        return None


def tiene_procedimiento(datos, resultado, resolver):
    rutas = ('general_fields.retenido_n4', 'general_fields.retenido_3_8',
             'general_fields.retenido_3_4', 'general_fields.metodo_especificado',
             'general_fields.metodo_abc', 'general_fields.metodo_proctor')
    salida = ('results.proctor_abc', 'proctor_abc', 'results.metodo_abc', 'metodo_abc')
    return any(resolver(datos, k) is not None for k in rutas) or any(
        resolver(resultado, k) is not None for k in salida)


def validar(datos, resultado, resolver):
    """Equivalencia con proctorABC.js y verificación adicional del equipo.

    Requiere 4 probetas medibles y dimensiones reales. Una recomendación
    automática sólo existe si el usuario conservó el campo de selección.
    """
    errores = []
    campo = lambda ruta: resolver(datos, 'general_fields.' + ruta)
    porcentajes = [_numero(campo(c)) for c in ('retenido_n4', 'retenido_3_8', 'retenido_3_4')]
    if any(v is None or not 0 <= v <= 100 for v in porcentajes):
        return None, ['faltan retenidos acumulados válidos (0 a 100 %) de Nº 4, 3/8 y 3/4']
    n4, p38, p34 = porcentajes
    if p34 > p38 or p38 > n4:
        return None, ['retenidos acumulados incoherentes entre tamices']
    if p34 >= 30:
        return None, ['retenido 3/4 >= 30 %: borde 30 requiere revisión, >30 fuera de alcance']
    especificado = campo('metodo_especificado')
    if especificado is None or not str(especificado).strip():
        return None, ['falta método especificado/Automático conservado en el ensayo']
    opcion = str(especificado).strip().upper()
    if opcion not in ('A', 'B', 'C', 'AUTOMATICO', 'AUTOMÁTICO'):
        return None, ['método especificado desconocido']
    recomendado = 'A' if n4 <= 20 else ('B' if p38 <= 20 else 'C')
    metodo = recomendado if opcion.startswith('AUTOM') else opcion
    if (metodo == 'A' and n4 > 20) or (metodo == 'B' and p38 > 20):
        return None, ['método especificado incompatible con la gradación']
    guardado = (resolver(resultado, 'results.proctor_abc.metodo') or
               resolver(resultado, 'proctor_abc.metodo') or
               resolver(resultado, 'results.metodo_abc') or
               resolver(resultado, 'metodo_abc'))
    if guardado is not None and str(guardado).strip().upper() != metodo:
        return None, ['método calculado distinto del resultado histórico almacenado']
    golpes = 56 if metodo == 'C' else 25
    diametro_nominal = 15.24 if metodo == 'C' else 10.16
    medidas = {}
    for campo_nombre in ('diametro_cm', 'altura_cm', 'golpes_por_capa',
                         'numero_capas', 'masa_martillo_lb'):
        medidas[campo_nombre] = _numero(campo(campo_nombre))
        if medidas[campo_nombre] is None:
            errores.append('falta equipo real: ' + campo_nombre)
    if errores:
        return None, errores
    if not (medidas['altura_cm'] > 0 and medidas['diametro_cm'] > 0 and
            abs(medidas['diametro_cm'] - diametro_nominal) <= diametro_nominal * .05):
        errores.append('diámetro real incompatible con molde nominal o altura inválida')
    if (medidas['golpes_por_capa'] != golpes or medidas['numero_capas'] != 5 or
            abs(medidas['masa_martillo_lb'] - 10) > .25):
        errores.append('golpes/capas/martillo declarados incompatibles con MTC E 115')
    moldes = []
    capsulas = []
    humedad = []
    for i in range(1, 5):
        m = {}
        h = {}
        for campo_nombre in ('masa_molde', 'masa_suelo_humedo_molde'):
            m[campo_nombre] = _numero(resolver(datos, f'tables.datos_ensayo.m{i}.{campo_nombre}'))
        h['capsula_nro'] = resolver(datos, f'tables.calculo_humedad.m{i}.capsula_nro')
        for campo_nombre in ('masa_capsula', 'masa_capsula_suelo_humedo', 'masa_capsula_suelo_seco'):
            h[campo_nombre] = _numero(resolver(datos, f'tables.calculo_humedad.m{i}.{campo_nombre}'))
        if (m['masa_molde'] is None or m['masa_suelo_humedo_molde'] is None or
                m['masa_molde'] < 0 or m['masa_suelo_humedo_molde'] <= m['masa_molde']):
            errores.append(f'probeta {i}: masas de molde/húmedo incompletas o inválidas')
        if (h['capsula_nro'] is None or str(h['capsula_nro']).strip() == '' or
                any(h[k] is None for k in ('masa_capsula','masa_capsula_suelo_humedo','masa_capsula_suelo_seco'))):
            errores.append(f'probeta {i}: cápsula o masas de humedad incompletas')
        elif not (0 <= h['masa_capsula'] < h['masa_capsula_suelo_seco']
                  <= h['masa_capsula_suelo_humedo']):
            errores.append(f'probeta {i}: masas húmeda/seca/tara incoherentes')
        else:
            humedad.append(100 * (h['masa_capsula_suelo_humedo'] - h['masa_capsula_suelo_seco']) /
                           (h['masa_capsula_suelo_seco'] - h['masa_capsula']))
        moldes.append(m)
        capsulas.append(h)
    if len(humedad) == 4 and any(abs(humedad[i]-humedad[j]) < 1e-5
                                 for i in range(4) for j in range(i+1, 4)):
        errores.append('humedades repetidas: curva cúbica indeterminada')
    if errores:
        return None, errores
    return {'metodo': metodo, 'especificado': str(especificado),
            'retenidos': porcentajes, 'medidas': medidas, 'golpes': golpes,
            'capas': 5, 'diametro_nominal': diametro_nominal,
            'tamiz_mm': {'A':4.75,'B':9.5,'C':19}[metodo],
            'moldes': moldes, 'capsulas': capsulas}, []


def poblar(hoja, ensayo, meta):
    """Construye todas las fórmulas dentro de una sola hoja por ensayo."""
    contrato = ensayo['_proctor_contrato']
    cal = ensayo.get('calicata') or {}
    est = ensayo.get('estrato') or {}
    hoja.escribir(1, 1, 'GRTC · PROCTOR MODIFICADO — MTC E 115 · PROCEDIMIENTO A/B/C')
    hoja.escribir(1, 2, 'FICHA AUXILIAR: correspondencia editorial con F_PR original pendiente de aceptación')
    for celda, valor in {'A3':'Ensayo', 'B3':ensayo['id'], 'C3':'Calicata',
                         'D3':cal.get('codigo') or cal.get('nombre') or '',
                         'E3':'Estrato','F3':est.get('orden') or '',
                         'A4':'Proyecto','B4':(meta.get('proyecto') or {}).get('nombre_proyecto') or '',
                         'A6':'Retenidos acumulados (%)','B7':'Nº 4','C7':'3/8','D7':'3/4',
                         'A9':'Método especificado', 'D9':'Método validado',
                         'A11':'Capas teóricas','C11':'Golpes/capa teóricos','E11':'Diámetro nominal (mm)',
                         'G11':'Tamiz (mm)', 'A13':'Golpes/capa aplicados',
                         'C13':'Capas aplicadas','E13':'Martillo (lb)','G13':'Diámetro medido (cm)',
                         'I13':'Altura medida (cm)','K13':'Volumen medido (cm³)',
                         'A17':'Cuatro puntos de compactación',
                         'A19':'Masa molde (g)','A20':'Molde + suelo húmedo (g)',
                         'A21':'Cápsula Nº','A22':'Masa cápsula (g)',
                         'A23':'Cápsula + suelo húmedo (g)', 'A24':'Cápsula + suelo seco (g)',
                         'A25':'Masa suelo húmedo (g)','A26':'Masa agua (g)',
                         'A27':'Masa suelo seco (g)','A28':'Densidad húmeda (g/cm³)',
                         'A29':'Humedad (%)','A30':'Densidad seca (g/cm³)',
                         'A32':'Máxima densidad seca (g/cm³)','D32':'Humedad óptima (%)',
                         'A34':'COEFICIENTES CÚBICOS (cuatro probetas válidas)',
                         'A35':'a3','A36':'a2','A37':'a1','A38':'a0',
                         'G40':'Humedad para curva (%)','H40':'Densidad seca interpolada',
                         'J40':'Malla P0 humedad (201 nodos)','K40':'Malla P0 densidad seca',
                         'A42':'AJUSTE PROVISIONAL P0: cúbica de cuatro puntos, malla 201 nodos de mín-5% rango a máx+5% rango.',
                         'A43':'P0 requiere máximo ESTRICTAMENTE dentro de humedades medidas; no publica máximos extrapolados.',
                         'A44':'La plantilla Excel individual vigente todavía utiliza la malla sin esta guarda. Aprobación de laboratorio pendiente.',
                         'A45':'Estado del ajuste:'}.items():
        hoja.escribir(*_ref(celda), valor)
    trazado = []
    def entrada(ref, ruta, valor):
        hoja.escribir(*_ref(ref), valor)
        trazado.append(('datos.' + ruta, ref))
    for i, key in enumerate(('retenido_n4','retenido_3_8','retenido_3_4'), start=2):
        entrada(chr(64+i)+'8','general_fields.'+key,contrato['retenidos'][i-2])
    entrada('B9','general_fields.metodo_especificado',contrato['especificado'])
    for ref, key in [('B13','golpes_por_capa'),('D13','numero_capas'),('F13','masa_martillo_lb'),
                     ('H13','diametro_cm'),('J13','altura_cm')]:
        entrada(ref,'general_fields.'+key,contrato['medidas'][key])
    for i, col in enumerate('BCDE', start=1):
        hoja.escribir(*_ref(col+'18'), 'Probeta ' + str(i))
        for row,key in [(19,'masa_molde'),(20,'masa_suelo_humedo_molde')]:
            entrada(col+str(row),f'tables.datos_ensayo.m{i}.{key}',contrato['moldes'][i-1][key])
        for row,key in [(21,'capsula_nro'),(22,'masa_capsula'),
                        (23,'masa_capsula_suelo_humedo'),(24,'masa_capsula_suelo_seco')]:
            entrada(col+str(row),f'tables.calculo_humedad.m{i}.{key}',contrato['capsulas'][i-1][key])
    hoja.escribir_formula('F9',
        'IF(OR(COUNT(B8:D8)<>3,MIN(B8:D8)<0,MAX(B8:D8)>100,D8>C8,C8>B8,D8>=30),"",'
        'IF(OR(UPPER(TRIM(B9))="AUTOMATICO",UPPER(TRIM(B9))="AUTOMÁTICO"),'
        'IF(B8<=20,"A",IF(C8<=20,"B","C")),'
        'IF(AND(OR(UPPER(TRIM(B9))="A",UPPER(TRIM(B9))="B",UPPER(TRIM(B9))="C"),'
        'NOT(AND(UPPER(TRIM(B9))="A",B8>20)),NOT(AND(UPPER(TRIM(B9))="B",C8>20))),'
        'UPPER(TRIM(B9)),"")))')
    hoja.escribir_formula('B11','IF(F9="","",5)')
    hoja.escribir_formula('D11','IF(F9="","",IF(F9="C",56,25))')
    hoja.escribir_formula('F11','IF(F9="","",IF(F9="C",152.4,101.6))')
    hoja.escribir_formula('H11','IF(F9="","",IF(F9="A",4.75,IF(F9="B",9.5,19)))')
    hoja.escribir_formula('L13',
        'IF(AND(F9<>"",ISNUMBER(B13),B13=D11,ISNUMBER(D13),D13=B11,'
        'ISNUMBER(F13),ABS(F13-10)<=0.25,ISNUMBER(H13),H13>0,'
        'ABS(H13-F11/10)<=F11/10*0.05,ISNUMBER(J13),J13>0),ROUND(PI()*H13^2*J13/4,1),"")')
    for col in 'BCDE':
        def formula(fila, expr): hoja.escribir_formula(col+str(fila), expr)
        formula(25,f'IF(AND(ISNUMBER({col}19),ISNUMBER({col}20),{col}20>{col}19),{col}20-{col}19,"")')
        formula(26,f'IF(AND(ISNUMBER({col}23),ISNUMBER({col}24),{col}23>={col}24),{col}23-{col}24,"")')
        formula(27,f'IF(AND(ISNUMBER({col}22),ISNUMBER({col}24),{col}24>{col}22),{col}24-{col}22,"")')
        formula(28,f'IF(AND(ISNUMBER({col}25),ISNUMBER($L$13),$L$13>0),{col}25/$L$13,"")')
        formula(29,f'IF(AND(ISNUMBER({col}26),ISNUMBER({col}27),{col}27>0),{col}26/{col}27*100,"")')
        formula(30,f'IF(AND(ISNUMBER({col}28),ISNUMBER({col}29)),{col}28/(1+{col}29/100),"")')
    x = [f'{c}29' for c in 'BCDE']
    y = [f'{c}30' for c in 'BCDE']
    # Cuatro coeficientes de Lagrange: con exactamente cuatro puntos,
    # interpolación cúbica matemáticamente equivalente a LINEST del individual.
    # No aplicar fallback cuadrático ni aceptar probetas inexistentes.
    for potencia, ref in [(3,'B35'),(2,'B36'),(1,'B37'),(0,'B38')]:
        terminos = []
        for i in range(4):
            otros = [x[j] for j in range(4) if i != j]
            denom = '*'.join(f'({x[i]}-{v})' for v in otros)
            if potencia == 3: numerador = '1'
            elif potencia == 2: numerador = '-('+ '+'.join(otros)+')'
            elif potencia == 1: numerador = '('+'+'.join(f'{otros[j]}*{otros[k]}' for j in range(3) for k in range(j+1,3))+')'
            else: numerador = '-('+ '*'.join(otros)+')'
            terminos.append(f'{y[i]}*{numerador}/({denom})')
        hoja.escribir_formula(ref,'IFERROR(IF(AND(COUNT(B29:E30)=8,ISNUMBER($L$13),$L$13>0),'
                                   '('+'+'.join(terminos)+'),""),"")')
    # Malla de 201 muestras [min-5% rango, max+5% rango], igual que el
    # contrato vigente web/Excel individual. El máximo es discreto (primer
    # nodo vencedor), no el vértice analítico. Es P0, NO aprobación del método.
    # Excel_maestro.py fija el gráfico original en G41:H81 (41 puntos):
    # se mantiene una vista resumida sobre TODO el dominio y la malla oficial
    # de cálculo en J41:K241, sin editar ni copiar objetos VBA.
    minimo='MIN($B$29:$E$29)'
    rango='(MAX($B$29:$E$29)-MIN($B$29:$E$29))'
    inicio=f'({minimo}-0.05*{rango})'
    ancho=f'(1.1*{rango})'
    condicion='AND(COUNT($B$29:$E$30)=8,COUNT($B$35:$B$38)=4,ISNUMBER($L$13),$L$13>0)'
    for row in range(41,242):
        hoja.escribir_formula(f'J{row}',f'IF({condicion},{inicio}+{row-41}*{ancho}/200,"")')
        hoja.escribir_formula(f'K{row}',f'IF(AND(ISNUMBER(J{row}),{condicion}),'
                            f'$B$35*J{row}^3+$B$36*J{row}^2+$B$37*J{row}+$B$38,"")')
    for row in range(41,82):
        hoja.escribir_formula(f'G{row}',f'IF({condicion},{inicio}+{row-41}*{ancho}/40,"")')
        hoja.escribir_formula(f'H{row}',f'IF(AND(ISNUMBER(G{row}),{condicion}),'
                            f'$B$35*G{row}^3+$B$36*G{row}^2+$B$37*G{row}+$B$38,"")')
    # INDEX/MATCH conserva el desempate del primer nodo (web usa > y no >=).
    # Se exige argmáx estrictamente dentro de los puntos medidos, sin
    # extrapolación; por ello también se descartan ambos extremos de grilla.
    ganador='MATCH(MAX($K$41:$K$241),$K$41:$K$241,0)'
    humedad_ganadora=f'INDEX($J$41:$J$241,{ganador})'
    hoja.escribir_formula('B32',
        f'IF(COUNT($K$41:$K$241)<>201,"",IFERROR(IF(AND('
        f'{humedad_ganadora}>{minimo},{humedad_ganadora}<MAX($B$29:$E$29)),'
        f'MAX($K$41:$K$241),""),""))')
    hoja.escribir_formula('E32',
        f'IF(B32="","",INDEX($J$41:$J$241,MATCH(B32,$K$41:$K$241,0)))')
    hoja.escribir_formula('B45',
        'IF(F9="","PROCEDIMIENTO SIN VALIDAR",'
        'IF(COUNT(B29:E30)<>8,"MEDICIONES INCOMPLETAS",'
        'IF(COUNT(K41:K241)<>201,"CURVA CÚBICA NO CALCULABLE",'
        'IF(B32="","MÁXIMO FUERA DE HUMEDADES MEDIDAS: REVISAR ENSAYO",'
        '"P0 PROVISIONAL: PENDIENTE APROBACIÓN DE LABORATORIO"))))')
    return trazado


def _ref(value):
    letters = ''.join(v for v in value if v.isalpha())
    col = 0
    for letter in letters:
        col = col * 26 + ord(letter) - 64
    return col, int(''.join(v for v in value if v.isdigit()))
