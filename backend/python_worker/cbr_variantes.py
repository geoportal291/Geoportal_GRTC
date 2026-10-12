"""Contrato CBR variantes V1 y fórmulas para los formatos originales MTC.

No utiliza calibraciones del original. Corrección del origen es una lectura
revisada explícita, no una elección automática de tangente sin aprobación.
"""
import math
import unicodedata

VERSION='cbr-variantes-v1'
PENETRACIONES=(0,.635,1.27,1.905,2.54,3.175,3.81,5.08,6.35,7.62,10.16,12.7)
FORMATOS={'anillo':('Cbr (ANILLO)','CBR Anillo'),
          'inalterada':('Cbr(inalterado)','CBR Inalterado'),
          'a25':('Cbr_A25','CBR A25')}

def normal(valor):
    return ''.join(c for c in unicodedata.normalize('NFKD',str(valor or '').strip().lower()) if not unicodedata.combining(c))

def variante(datos,resolver):
    valor=normal(resolver(datos,'general_fields.variante_cbr'))
    return 'inalterada' if valor in ('inalterada','inalterado') else valor

def validar(datos,resolver):
    """Devuelve datos normalizados o motivos concretos de no integración."""
    tipo=variante(datos,resolver)
    faltas=[]; valores={}
    def num(path,positivo=False):
        raw=resolver(datos,path)
        try:
            value=float(raw) if raw not in ('',None) and not isinstance(raw,bool) else float('nan')
        except (ValueError,TypeError): value=float('nan')
        if not math.isfinite(value) or (positivo and value<=0):
            faltas.append(path+(' debe ser positivo' if positivo else ' ausente/no numérico'))
            return None
        valores[path]=value; return value
    if tipo not in FORMATOS: return None,['Variante CBR sin procedimiento verificado: '+tipo]
    calibration=normal(resolver(datos,'general_fields.calibracion_tipo'))
    permitidos={'anillo':('linear_lb',),'a25':('polynomial_lb',),'inalterada':('direct_kg',)}[tipo]
    if calibration not in permitidos: faltas.append('calibracion_tipo incompatible: '+calibration)
    for name in ('area_piston_cm2','carga_patron_01','carga_patron_02'):num('general_fields.'+name,True)
    if not str(resolver(datos,'general_fields.certificado_calibracion') or '').strip():faltas.append('certificado_calibracion ausente')
    if calibration!='direct_kg':
        for name in ('anillo_b','anillo_c'):num('general_fields.'+name)
        num('general_fields.anillo_escala',True)
        if calibration=='polynomial_lb':
            num('general_fields.anillo_a')
    cantidad=1 if tipo=='inalterada' else 3
    condicion=normal(resolver(datos,'tables.cbr_variante_moldes.m1.condicion'))
    if tipo=='inalterada' and condicion not in ('saturado','no saturado'):
        faltas.append('m1.condicion debe ser SATURADO o NO SATURADO')
    for i in range(1,cantidad+1):
        base=f'tables.cbr_variante_moldes.m{i}.'
        for field in ('diametro_cm','altura_util_cm'):num(base+field,True)
        for field in ('peso_molde','peso_molde_suelo_antes','peso_molde_suelo_despues',
                      'tara_antes','humedo_antes','seco_antes','tara_despues','humedo_despues','seco_despues'):
            num(base+field)
        for field in ('peso_molde','tara_antes','tara_despues'):
            if valores.get(base+field) is not None and valores[base+field]<0:faltas.append(base+field+' negativo')
        for suffix in ('antes','despues'):
            total=valores.get(base+'peso_molde_suelo_'+suffix);molde=valores.get(base+'peso_molde')
            if None not in (total,molde) and total<=molde:faltas.append(base+'masa total '+suffix+' debe superar molde')
        origen=num(base+'correccion_origen_mm')
        if origen is not None and not 0<=origen<=PENETRACIONES[-1]-5.08:faltas.append(base+'correccion_origen_mm fuera de curva')
        for sufijo in ('antes','despues'):
            tara=valores.get(base+'tara_'+sufijo);hum=valores.get(base+'humedo_'+sufijo);seco=valores.get(base+'seco_'+sufijo)
            if None not in (tara,hum,seco) and not hum>=seco>tara:faltas.append(base+'humedad '+sufijo+' requiere húmedo >= seco > tara')
        for h in ((0,96) if tipo=='inalterada' else (0,24,48,72,96)):num(f'tables.cbr_variante_expansion.h{h}.m{i}_mm')
        inicial=valores.get(f'tables.cbr_variante_expansion.h0.m{i}_mm');final=valores.get(f'tables.cbr_variante_expansion.h96.m{i}_mm')
        if None not in (inicial,final) and final<inicial:faltas.append(f'm{i}: expansión final inferior a inicial')
        for p in range(12):
            value=num(f'tables.cbr_variante_penetracion.p{p}.m{i}_dial')
            if value is not None and value<0:faltas.append(f'penetración p{p} m{i} negativa')
            if value is not None and calibration!='direct_kg':
                escala=valores.get('general_fields.anillo_escala');b=valores.get('general_fields.anillo_b');c=valores.get('general_fields.anillo_c');a=valores.get('general_fields.anillo_a',0)
                if None not in (escala,b,c,a) and a*(value*escala)**2+b*value*escala+c<0:faltas.append(f'm{i}: calibración genera carga negativa p{p}')
    if faltas:return None,faltas
    return {'tipo':tipo,'calibracion':calibration,'cantidad':cantidad,'condicion':condicion,'valores':valores},[]

def interpolacion(xrange,yrange,target):
    k=f'MATCH({target},{xrange},1)'
    lowx=f'INDEX({xrange},{k})';highx=f'INDEX({xrange},{k}+1)'
    lowy=f'INDEX({yrange},{k})';highy=f'INDEX({yrange},{k}+1)'
    return f'IF({target}=MAX({xrange}),INDEX({yrange},ROWS({yrange})),{lowy}+({target}-{lowx})*({highy}-{lowy})/({highx}-{lowx}))'

def poblar(hoja,ensayo,meta,resolver,parsear,numero_col,sanear,avisos):
    datos=ensayo.get('datos_ensayo') or {}
    contrato,errores=validar(datos,resolver)
    if errores:raise ValueError('CBR variante incompleta: '+', '.join(errores[:8]))
    tipo=contrato['tipo'];a25=tipo=='a25';inalter=tipo=='inalterada'
    tpl=FORMATOS[tipo][0]
    sanear({tpl:hoja})
    def valor(ref,val):
        key=parsear(ref);hoja.formulas.discard(key)
        cell=hoja.celdas.get(key)
        if cell is not None:
            for f in cell.findall('m:f',hoja.ns):cell.remove(f)
        hoja.escribir(*key,'' if val is None else val)
    trazado=[]
    def dato(ref,path):
        valor(ref,contrato['valores'].get(path,resolver(datos,path)))
        trazado.append((path,ref))
    # Un clon por ensayo no debe cambiar con el selector global Res.
    cal=ensayo.get('calicata') or {};est=ensayo.get('estrato') or {};proy=meta.get('proyecto') or {}
    headers={'C2':proy.get('nombre_proyecto'),'C4':cal.get('codigo') or cal.get('nombre'),
             'F4':proy.get('distrito'),'I4':proy.get('provincia'),'L4':proy.get('departamento'),'O4':proy.get('departamento'),
             'C5':proy.get('solicitante'),'L5':cal.get('coordenada_este'),'O5':cal.get('coordenada_norte'),
             'C7':cal.get('codigo') or cal.get('nombre'),'F7':cal.get('codigo'),'I7':est.get('nombre') or est.get('orden'),
             'L7':f'{est.get("cota_inicial","")} - {est.get("cota_final","")}','O7':cal.get('lado'),'C8':cal.get('fecha_ejecucion')}
    for ref,value in headers.items():valor(ref,value)
    # Parámetros propios y visibles fuera del área de impresión histórica.
    params={'EA2':'area_piston_cm2','EA3':'carga_patron_01','EA4':'carga_patron_02',
            'EA5':'anillo_a','EA6':'anillo_b','EA7':'anillo_c','EA8':'anillo_escala',
            'EA9':'certificado_calibracion','EA10':'calibracion_tipo','EA11':'variante_cbr'}
    for ref,field in params.items():
        valor('DZ'+ref[2:],field);dato(ref,'general_fields.'+field)
    for (col,row),cell in list(hoja.celdas.items()):
        f=cell.find('m:f',hoja.ns)
        if f is not None and f.text and ('RANDBETWEEN' in f.text or 'Res!' in f.text):
            valor(numero_col(col)+str(row),None)
    if inalter:
        valor('E16','No aplica');valor('E17','No aplica');valor('E18',contrato['condicion'].upper())
    else:
        for ref in (('O93','O94') if a25 else ('O97','O98')):
            dato(ref,'general_fields.'+('mds_referencia' if ref in ('O93','O97') else 'och_referencia'))
        if resolver(datos,'general_fields.mds_referencia') in (None,''):
            avisos.add(f'Ensayo {ensayo["id"]}: sin MDS real de referencia; CBR al 95/100% no disponible.')
    for i in range(1,contrato['cantidad']+1):
        base=f'tables.cbr_variante_moldes.m{i}.'
        left='E' if inalter else ('E','I','M')[i-1]
        right='G' if inalter else ('G','K','O')[i-1]
        offset=1 if a25 else 0
        molde_row=15+offset;mass_row=19+offset;volume_row=22+offset
        dato(f'{left}{molde_row}',base+'codigo_molde')
        if inalter:
            mass_row=19;volume_row=23
            for ref,field in [('U18','peso_molde_suelo_antes'),('V18','peso_molde_suelo_despues'),('U19','peso_molde'),('V19','peso_molde'),('U20','altura_util_cm'),('V20','altura_util_cm')]:dato(ref,base+field)
            before=contrato['condicion']=='no saturado';suffix='antes' if before else 'despues'
            dato('E19',base+'peso_molde_suelo_'+suffix);dato('E20',base+'peso_molde');dato('E21',base+'altura_util_cm')
            for row,field in [(25,'tara'),(26,'humedo'),(27,'seco')]:dato(f'E{row}',base+field+'_'+suffix)
            volume='IF(AND(COUNT(EA12,E21)=2,EA12>0,E21>0'+(',COUNT(EA28:EA29)=2,EA29>=EA28' if not before else '')+'),PI()*(EA12/2)^2*E21'+('+(EA29-EA28)/10*PI()*(EA12/2)^2' if not before else '')+',"")'
            for row,f in [(22,'E19-E20'),(23,volume),(24,'E22/E23'),(28,'E26-E27'),(29,'E27-E25'),(30,'E28/E29*100'),(31,'E24/(1+E30/100)')]:hoja.escribir_formula('E'+str(row),f)
            dato('EA12',base+'diametro_cm')
        else:
            for col,suffix in [(left,'antes'),(right,'despues')]:
                dato(f'{col}{mass_row}',base+'peso_molde_suelo_'+suffix)
                dato(f'{col}{mass_row+1}',base+'peso_molde')
                for row,field in [(24+offset,'tara'),(25+offset,'humedo'),(26+offset,'seco')]:dato(f'{col}{row}',base+field+'_'+suffix)
                hoja.escribir_formula(f'{col}{mass_row+2}',f'{col}{mass_row}-{col}{mass_row+1}')
            dato(f'EA{20+i*5}',base+'diametro_cm');dato(f'EA{21+i*5}',base+'altura_util_cm')
            hoja.escribir_formula(f'{left}{volume_row}',f'IF(AND(COUNT(EA{20+i*5}:EA{21+i*5})=2,EA{20+i*5}>0,EA{21+i*5}>0),PI()*(EA{20+i*5}/2)^2*EA{21+i*5},"")')
            hoja.escribir_formula(f'{right}{volume_row}',f'IF(AND(ISNUMBER({left}{volume_row}),COUNT(EA{23+i*5}:EA{24+i*5})=2,EA{24+i*5}>=EA{23+i*5}),{left}{volume_row}+PI()*(EA{20+i*5}/2)^2*(EA{24+i*5}-EA{23+i*5})/10,"")')
            for col in (left,right):
                for row,f in [(23+offset,f'{col}{21+offset}/{col}{volume_row}'),(27+offset,f'{col}{25+offset}-{col}{26+offset}'),(28+offset,f'{col}{26+offset}-{col}{24+offset}'),(29+offset,f'{col}{27+offset}/{col}{28+offset}*100'),(30+offset,f'{col}{23+offset}/(1+{col}{29+offset}/100)')]:hoja.escribir_formula(col+str(row),f)
        dato(f'EA{23+i*5}',f'tables.cbr_variante_expansion.h0.m{i}_mm')
        dato(f'EA{24+i*5}',f'tables.cbr_variante_expansion.h96.m{i}_mm')
        # Las validaciones también permanecen al editar el archivo en Excel.
        if inalter:
            hoja.escribir_formula('E24','IF(AND(COUNT(E19:E20,E23)=3,E20>=0,E19>E20,E23>0),(E19-E20)/E23,"")')
            hoja.escribir_formula('E30','IF(AND(COUNT(E25:E27)=3,E25>=0,E26>=E27,E27>E25),(E26-E27)/(E27-E25)*100,"")')
            hoja.escribir_formula('E31','IF(AND(ISNUMBER(E24),ISNUMBER(E30)),E24/(1+E30/100),"")')
        else:
            for col in (left,right):
                mass=f'{col}{mass_row}';empty=f'{col}{mass_row+1}';vol=f'{col}{volume_row}'
                tare=f'{col}{24+offset}';wet=f'{col}{25+offset}';dry=f'{col}{26+offset}'
                density=f'{col}{23+offset}';humidity=f'{col}{29+offset}'
                hoja.escribir_formula(density,f'IF(AND(COUNT({mass},{empty},{vol})=3,{empty}>=0,{mass}>{empty},{vol}>0),({mass}-{empty})/{vol},"")')
                hoja.escribir_formula(humidity,f'IF(AND(COUNT({tare},{wet},{dry})=3,{tare}>=0,{wet}>={dry},{dry}>{tare}),({wet}-{dry})/({dry}-{tare})*100,"")')
                hoja.escribir_formula(f'{col}{30+offset}',f'IF(AND(ISNUMBER({density}),ISNUMBER({humidity})),{density}/(1+{humidity}/100),"")')
        exp_row=37 if (a25 or inalter) else 36
        exp_col='O' if inalter else ('G','K','O')[i-1]
        for j,h in enumerate((0,24,48,72,96)):
            if inalter and h not in (0,96):continue
            row=37+(1 if h==96 else 0) if inalter else exp_row+j
            dato(exp_col+str(row),f'tables.cbr_variante_expansion.h{h}.m{i}_mm')
            if not inalter:
                outcol=numero_col(parsear(exp_col+'1')[0]+1)
                hoja.escribir_formula(outcol+str(row),f'({exp_col}{row}-{exp_col}{exp_row})/10/EA{21+i*5}*100')
        # Nuevas curvas usan exactamente doce puntos medidos.
        xcol='L' if inalter else 'B';ycol='N' if inalter else ('F','J','N')[i-1]
        dialcol='M' if inalter else ('E','I','M')[i-1]
        start=18 if inalter else (48 if a25 else 47)
        for p,mm in enumerate(PENETRACIONES):
            row=start+p;valor(xcol+str(row),mm);dato(dialcol+str(row),f'tables.cbr_variante_penetracion.p{p}.m{i}_dial')
            dial=dialcol+str(row)
            carga=dial if inalter else (f'({dial}*$EA$8*$EA$6+$EA$7)*0.453592' if tipo=='anillo' else f'($EA$5*({dial}*$EA$8)^2+$EA$6*({dial}*$EA$8)+$EA$7)*0.453592')
            validcal='TRUE' if inalter else ('COUNT($EA$6:$EA$8)=3' if tipo=='anillo' else 'COUNT($EA$5:$EA$8)=4')
            scale='' if inalter else ',$EA$8>0'
            hoja.escribir_formula(ycol+str(row),f'IF(AND(ISNUMBER({dial}),{dial}>=0,ISNUMBER($EA$2),$EA$2>0,LEN(TRIM($EA$9))>0,$EA$10="{contrato["calibracion"]}",{validcal}{scale}),IF({carga}>=0,{carga}/$EA$2,""),"")')
        xr=f'${xcol}${start}:${xcol}${start+11}';yr=f'${ycol}${start}:${ycol}${start+11}'
        origin=f'$EA${40+i}';dato(origin.replace('$',''),base+'correccion_origen_mm')
        results=[('O22','O25')] if inalter else [(('G','K','O')[i-1]+str(51+offset),('G','K','O')[i-1]+str(54+offset))]
        r1,r2=results[0]
        for ref,target in ((r1,'2.54'),(r2,'5.08')):
            targetexpr=f'({target}+{origin})'
            hoja.escribir_formula(ref,f'IF(AND(COUNT({xr},{yr})=24,ISNUMBER({origin}),{origin}>=0,{targetexpr}<=MAX({xr})),{interpolacion(xr,yr,targetexpr)},"")')
        if not inalter:
            for ref,param in ((f'D{51+offset}','$EA$3'),(f'D{54+offset}','$EA$4')):hoja.escribir_formula(ref,param)
        a=f'EA{50+i*4}';b=f'EA{51+i*4}';final=f'EA{52+i*4}';repeat=f'EA{53+i*4}'
        hoja.escribir_formula(a,f'IF(AND(ISNUMBER({r1}),ISNUMBER($EA$3),$EA$3>0),{r1}/$EA$3*100,"")');hoja.escribir_formula(b,f'IF(AND(ISNUMBER({r2}),ISNUMBER($EA$4),$EA$4>0),{r2}/$EA$4*100,"")')
        dato(repeat,base+'repeticion_confirmada')
        hoja.escribir_formula(final,f'IF(AND(ISNUMBER({a}),ISNUMBER({b})),IF({b}>{a},IF(OR({repeat}="Si",{repeat}="Sí"),{b},""),{a}),"")')
        if inalter:hoja.escribir_formula('O48',final)
        else:
            h1=99 if a25 else 103;h2=105 if a25 else 109
            cbcol='Y' if a25 else 'T';dscol='Z' if a25 else 'U'
            # No publicar interpolación a MDS como adoptable si todavía
            # falta confirmar una repetición requerida por el laboratorio.
            hoja.escribir_formula(cbcol+str(h1+i-1),f'IF(ISNUMBER({final}),{a},"")')
            hoja.escribir_formula(cbcol+str(h2+i-1),f'IF(ISNUMBER({final}),{b},"")')
        valor(f'DZ{50+i*4}','CBR 0.1% m'+str(i));valor(f'DZ{51+i*4}','CBR 0.2% m'+str(i));valor(f'DZ{52+i*4}','CBR adoptado% m'+str(i))
    if not inalter:
        cbcol='Y' if a25 else 'T';dscol='Z' if a25 else 'U';h1=99 if a25 else 103;h2=105 if a25 else 109
        mds='O93' if a25 else 'O97'
        for output,start,mult in ((('P98' if a25 else 'P110'),h1,'1'),(('P99' if a25 else 'P111'),h1,'.95'),(('P100' if a25 else 'P112'),h2,'1'),(('P101' if a25 else 'P113'),h2,'.95')):
            target=f'({mds}*{mult})';y=f'{cbcol}{start}:{cbcol}{start+2}';x=f'{dscol}{start}:{dscol}{start+2}'
            formula=f'IF(AND(COUNT({x},{y})=6,ISNUMBER({mds}),{target}>=MIN({x}),{target}<=MAX({x}),{dscol}{start}>{dscol}{start+1},{dscol}{start+1}>{dscol}{start+2}),IF({target}>={dscol}{start+1},TREND({cbcol}{start}:{cbcol}{start+1},{dscol}{start}:{dscol}{start+1},{target}),TREND({cbcol}{start+1}:{cbcol}{start+2},{dscol}{start+1}:{dscol}{start+2},{target})),"")'
            hoja.escribir_formula(output,formula)
        valor('D115' if a25 else 'D119','Curvas propias del ensayo; interpolación 95/100 sólo si densidades ordenadas y MDS dentro del intervalo. Ver CBR adoptado por molde y repetición en DZ/EA.')
    avisos.add(f'Ensayo {ensayo["id"]}: {VERSION}; corrección de origen declarada manualmente. Si CBR 0.2 supera 0.1, adoptar sólo con repetición confirmada; revisar parámetro CBR adoptado de la hoja.')
    return trazado
