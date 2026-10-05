# -*- coding: utf-8 -*-
"""Builder del MAESTRO INTEGRADO de mecánica de suelos.

Fusiona backend/templates/maestro_mtc_original.xlsm (61 hojas, base) con
backend/templates/perfil_original.xlsm (15 hojas de perfiles estratigráficos),
migrando hojas (COM, en una sola operación para preservar formatos, fórmulas,
gráficos e imágenes), código VBA (prefijo pf_, reescritura de CodeNames y
nombres de pestaña renombrados) y referencias externas [N]Hoja! -> Hoja!.

Los originales NUNCA se modifican: todo se trabaja sobre copias temporales.

Fases:
  1. build      : genera backend/templates/maestro_integrado.xlsm CON los
                  datos de ejemplo (San Pablo) — sirve para verificar recálculo.
  2. verificar  : CalculateFullRebuild + errores #REF!/#NAME? + LinkSources
                  + conteo de líneas VBA migrado -> maestro_build_log.json.
  3. san pablo  : inventario de ocurrencias -> san_pablo_reporte.json.
  4. limpiar    : borra las CONSTANTES de datos de ejemplo (conserva fórmulas
                  y encabezados) y guarda el integrado final.
  5. verificar2 : re-verifica sin datos (solo #REF!/#NAME?; #N/A es el estado
                  esperado "sin datos").

Uso:
  python construir_maestro.py            # fases 1-5 completas
  python construir_maestro.py --no-limpiar   # fases 1-3 (deja los ejemplos)
"""
import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

import win32com.client
from pywintypes import com_error

RAIZ = Path(__file__).resolve().parents[2]
DIR_MTC = RAIZ / 'backend' / 'templates' / 'maestro_mtc_original.xlsm'
DIR_PERFIL = RAIZ / 'backend' / 'templates' / 'perfil_original.xlsm'
DIR_SALIDA = RAIZ / 'backend' / 'templates' / 'maestro_integrado.xlsm'
DIR_LOG = Path(__file__).resolve().parent / 'maestro_build_log.json'
DIR_SANPABLO = Path(__file__).resolve().parent / 'san_pablo_reporte.json'
DIR_VBA = Path(__file__).resolve().parent / 'vba_perfil'

PESTANAS_DUPLICADAS = {'BD_PR': 'BD_PR_PE', 'TRAMO': 'TRAMO_PE'}
# CodeName original de cada hoja del perfil (inventario COM previo).
CODENAME_VIEJO_POR_PESTANA = {
    'EVALUACION': 'Hoja15', 'Resumen': 'Hoja1', 'cotasT_I': 'Hoja2',
    'cotas T-VI': 'Hoja3', 'Hoja1': 'Hoja4', 'TEXTO': 'Hoja5',
    'DIBUJAR POLILINEAS': 'Hoja6', 'BD_PR_PE': 'Hoja31', 'PE_PRINT': 'Hoja7',
    'PE_PRINT2': 'Hoja8', 'coordenadas': 'Hoja9', 'Registro': 'Hoja12',
    'TRAMO_PE': 'Hoja30', 'Hoja2': 'Hoja10'}
HOJAS_VERIFICAR = ['Res', 'F_GR', 'F_LA', 'F_HU', 'F_PR', 'F_CBR', 'BD_', 'BD_PR',
                   'BD_ENS', 'GR_DB', 'LL_DB', 'HUM_DB', 'PR_DE_BD', 'PR_HU_BD']
ERRORES_DUROS = ('#REF!', '#NAME?', '#VALUE!')


def sanear_dibujos(ruta: Path):
    """openpyxl valida pitchFamily de fuentes con max=52 mientras Excel acepta
    bytes completos: se elimina el atributo (Excel aplica su valor por defecto)
    para que el worker runtime pueda abrir el libro."""
    import zipfile
    import re as _re
    patron = _re.compile(rb'\s*pitchFamily="(\d+)"')
    reemplazos = 0
    entrada_tmp = ruta.with_suffix('.tmp.xlsm')
    with zipfile.ZipFile(ruta) as origen, \
            zipfile.ZipFile(entrada_tmp, 'w', zipfile.ZIP_DEFLATED) as destino:
        for item in origen.infolist():
            datos = origen.read(item.filename)
            if item.filename.startswith('xl/drawings/') and item.filename.endswith('.xml'):
                datos, n = patron.subn(b'', datos)
                reemplazos += n
            destino.writestr(item, datos)
    entrada_tmp.replace(ruta)
    return reemplazos


def abrir_excel():
    excel = win32com.client.DispatchEx('Excel.Application')
    excel.Visible = False
    excel.DisplayAlerts = False
    excel.EnableEvents = False
    excel.AutomationSecurity = 3
    return excel


def pestañas_entrantes(wb_perfil):
    return [s.Name for s in wb_perfil.Worksheets]


def exportar_vba(wb_perfil, destino: Path):
    destino.mkdir(parents=True, exist_ok=True)
    exportados = []
    for comp in wb_perfil.VBProject.VBComponents:
        if comp.Type in (1, 2, 3) and comp.Name != 'ThisWorkbook':
            ext = {1: '.bas', 2: '.cls', 3: '.frm'}[comp.Type]
            ruta = destino / f'{comp.Name}{ext}'
            comp.Export(str(ruta))
            exportados.append({'nombre': comp.Name, 'tipo': comp.Type,
                               'lineas': comp.CodeModule.CountOfLines,
                               'archivo': ruta.name})
    return exportados


def codenames_usados(dir_vba: Path):
    """CodeNames referenciados como objeto (HojaNN.) en el código del perfil."""
    usados = set()
    for ruta in dir_vba.glob('*.bas'):
        texto = ruta.read_text(encoding='latin-1', errors='replace')
        usados.update(re.findall(r'\bHoja(\d+)\b(?=\s*\.|\s*$)', texto, re.M))
    return {f'Hoja{n}' for n in usados}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--no-limpiar', action='store_true',
                    help='No borrar los datos de ejemplo tras verificar')
    args = ap.parse_args()

    if DIR_VBA.exists():
        shutil.rmtree(DIR_VBA)
    tmp = Path(tempfile.mkdtemp(prefix='grtc-maestro-build-'))
    log = {'fases': [], 'avisos': [], 'errores': []}
    excel = abrir_excel()
    wb_mtc = wb_perfil = None
    try:
        copia_mtc = tmp / 'mtc.xlsm'
        copia_perfil = tmp / 'perfil.xlsm'
        shutil.copy2(DIR_MTC, copia_mtc)
        shutil.copy2(DIR_PERFIL, copia_perfil)

        # ---- Fase 0: exportar VBA del perfil y análisis de CodeNames -------
        wb_perfil = excel.Workbooks.Open(str(copia_perfil), UpdateLinks=0,
                                         ReadOnly=True, AddToMru=False)
        exportados = exportar_vba(wb_perfil, DIR_VBA)
        log['vba_perfil'] = exportados
        usados = codenames_usados(DIR_VBA)
        faltantes = usados - set(CODENAME_VIEJO_POR_PESTANA.values())
        if faltantes:
            log['avisos'].append(f'CodeNames usados por el VBA sin mapa de reescritura: {sorted(faltantes)}')
        wb_perfil.Close(False)
        wb_perfil = None

        # ---- Fase 1: renombrar duplicados y copiar hojas -------------------
        wb_perfil = excel.Workbooks.Open(str(copia_perfil), UpdateLinks=0,
                                         ReadOnly=False, AddToMru=False)
        nombres_perfil = pestañas_entrantes(wb_perfil)
        for original, nuevo in PESTANAS_DUPLICADAS.items():
            if original in nombres_perfil:
                wb_perfil.Worksheets(original).Name = nuevo
                log['fases'].append(f'renombrada {original} -> {nuevo}')

        wb_mtc = excel.Workbooks.Open(str(copia_mtc), UpdateLinks=0,
                                      ReadOnly=False, AddToMru=False)
        hojas_mtc_antes = wb_mtc.Worksheets.Count
        # Posicional obligatorio: el dispatch dinámico ignora Copy(After=...).
        wb_perfil.Worksheets(pestañas_entrantes(wb_perfil)).Copy(
            None, wb_mtc.Sheets(wb_mtc.Sheets.Count))

        # ---- Fase 2: CodeNames nuevos de las hojas copiadas ----------------
        entradas = [s.Name for s in list(wb_mtc.Worksheets)[hojas_mtc_antes:]]
        codename_nuevo = {s.Name: s.CodeName for s in list(wb_mtc.Worksheets)[hojas_mtc_antes:]}
        mapa_codename = {viejo: codename_nuevo.get(pestaña)
                         for pestaña, viejo in CODENAME_VIEJO_POR_PESTANA.items()
                         if codename_nuevo.get(pestaña) and codename_nuevo.get(pestaña) != viejo}
        log['mapa_codename'] = mapa_codename
        log['hojas_copiadas'] = entradas

        # ---- Fase 3: fórmulas de las hojas copiadas ------------------------
        # Lectura por bloques (el Registro tiene ~150k filas: celda a celda es
        # inviable). Reescribir solo las celdas cuya fórmula cambió.
        regex_ext = re.compile(r'\[(\d+)\]([^\'!\[\]]+)!')
        nombres_hojas = {s.Name.strip() for s in wb_mtc.Worksheets}

        def reescribir_formulas(ws, transformar):
            cambios = 0
            try:
                usada = ws.UsedRange
                fila_fin = usada.Row + usada.Rows.Count - 1
                col_fin = usada.Column + usada.Columns.Count - 1
            except com_error as exc:
                log['avisos'].append(f'{ws.Name}: UsedRange ilegible ({exc.excepinfo[2] if exc.excepinfo else exc})')
                return 0
            CH = 1500
            for inicio in range(usada.Row, fila_fin + 1, CH):
                try:
                    bloque = ws.Range(ws.Cells(inicio, usada.Column),
                                      ws.Cells(min(inicio + CH - 1, fila_fin), col_fin))
                    formulas = bloque.Formula
                except com_error as exc:
                    log['avisos'].append(f'{ws.Name}: bloque {inicio} ilegible ({exc.excepinfo[2] if exc.excepinfo else exc})')
                    continue
                if not isinstance(formulas, tuple):
                    formulas = ((formulas,),)
                for i, fila_vals in enumerate(formulas):
                    for j, formula in enumerate(fila_vals):
                        if not isinstance(formula, str) or not formula.startswith('='):
                            continue
                        nueva = transformar(formula)
                        if nueva != formula:
                            try:
                                celda = ws.Cells(inicio + i, usada.Column + j)
                                if celda.HasArray:
                                    celda.FormulaArray = nueva
                                else:
                                    celda.Formula = nueva
                                cambios += 1
                            except com_error as exc:
                                log['avisos'].append(f'{ws.Name}!{inicio+i},{usada.Column+j}: no reescrita ({exc.excepinfo[2] if exc.excepinfo else exc})')
                del formulas
            return cambios

        def quitar_externas(formula):
            return regex_ext.sub(
                lambda m: m.group(2) + '!' if m.group(2).strip().strip("'") in nombres_hojas
                else m.group(0), formula)

        fix_externas = 0
        for pestaña in entradas:
            fix_externas += reescribir_formulas(wb_mtc.Worksheets(pestaña), quitar_externas)
        log['formulas_externas_reescritas'] = fix_externas

        # Nombres definidos del perfil (workbook-level): copiar si no colisionan
        nombres_prefijo = []
        try:
            coleccion_nombres = list(wb_perfil.Names)
        except com_error:
            coleccion_nombres = []
        for nombre in coleccion_nombres:
            try:
                refers = nombre.RefersTo
                nombre_name = nombre.Name
            except com_error:
                continue
            if nombre_name.startswith('_'):   # _FilterDatabase y ocultos del sistema
                continue
            if '[' in refers:      # apunta al libro externo original: saltar
                log['avisos'].append(f'nombre externo omitido: {nombre_name} -> {refers[:80]}')
                continue
            try:
                destino = nombre_name
                try:
                    wb_mtc.Names(destino)
                    destino = 'pf_' + nombre_name
                    nombres_prefijo.append((nombre_name, destino))
                except com_error:
                    pass
                wb_mtc.Names.Add(Name=destino, RefersTo=refers)
            except com_error as exc:
                log['avisos'].append(f'nombre no copiado {nombre_name}: {exc.excepinfo[2] if exc.excepinfo else exc}')
        if nombres_prefijo:
            def prefijar(formula):
                nueva = formula
                for original, prefijado in nombres_prefijo:
                    nueva = re.sub(rf"(?<![A-Za-z0-9_])'{re.escape(original)}'?(?![A-Za-z0-9_])",
                                   prefijado, nueva)
                return nueva
            for pestaña in entradas:
                reescribir_formulas(wb_mtc.Worksheets(pestaña), prefijar)

        # ---- Fase 4: reescribir e importar el VBA del perfil ---------------
        renombres = {k: v for k, v in PESTANAS_DUPLICADAS.items()}
        for comp_info in exportados:
            ruta = DIR_VBA / comp_info['archivo']
            texto = ruta.read_text(encoding='latin-1', errors='replace')
            for original, nuevo in renombres.items():
                texto = re.sub(rf'(Sheets?\(\s*"|Worksheets?\(\s*"){re.escape(original)}(")',
                               rf'\g<1>{nuevo}\g<2>', texto)
            for viejo, nuevo in mapa_codename.items():
                texto = re.sub(rf'\b{viejo}\b(?=\s*\.)', nuevo, texto)
            ruta.write_text(texto, encoding='latin-1')

        importados = []
        for comp_info in exportados:
            ruta = DIR_VBA / comp_info['archivo']
            comp = wb_mtc.VBProject.VBComponents.Import(str(ruta))
            comp.Name = 'pf_' + comp_info['nombre']
            importados.append({'nombre': comp.Name,
                               'lineas': comp.CodeModule.CountOfLines,
                               'original': comp_info['lineas']})
        log['vba_importado'] = importados

        # ---- Fase 5: guardar ------------------------------------------------
        if DIR_SALIDA.exists():
            DIR_SALIDA.unlink()
        wb_mtc.SaveAs(str(DIR_SALIDA), FileFormat=52)
        log['fases'].append(f'guardado {DIR_SALIDA.name} con {wb_mtc.Worksheets.Count} hojas')

        # ---- Fase 6: verificación con datos de ejemplo ----------------------
        excel.CalculateFullRebuild()
        enlaces = wb_mtc.LinkSources(1)  # xlExcelLinks
        log['enlaces_externos'] = list(enlaces) if enlaces else []
        errores = {}
        for hoja in entradas + HOJAS_VERIFICAR:
            try:
                ws = wb_mtc.Worksheets(hoja)
            except com_error:
                continue
            usada = ws.UsedRange
            for fila in range(1, min(usada.Rows.Count, 120) + 1):
                for col in range(1, min(usada.Columns.Count, 40) + 1):
                    val = ws.Cells(fila, col).Value
                    if isinstance(val, str) and any(e in val for e in ERRORES_DUROS):
                        errores[f'{hoja}!{ws.Cells(fila, col).Address}'] = val
        log['errores_con_datos'] = errores

        # ---- Fase 7: inventario San Pablo -----------------------------------
        sanpablo = {}
        for s in wb_mtc.Worksheets:
            hallazgo = s.Cells.Find('san pablo')
            if hallazgo is not None:
                celdas = []
                primero = hallazgo.Address
                while True:
                    celdas.append(hallazgo.Address)
                    hallazgo = s.Cells.FindNext(hallazgo)
                    if hallazgo is None or hallazgo.Address == primero:
                        break
                sanpablo[s.Name] = celdas[:20]
        DIR_SANPABLO.write_text(json.dumps(sanpablo, ensure_ascii=False, indent=1),
                                encoding='utf-8')
        log['san_pablo_hojas'] = {k: len(v) for k, v in sanpablo.items()}

        # ---- Fase 8: limpiar datos de ejemplo (constantes, no fórmulas) ------
        if not args.no_limpiar:
            borradas = 0
            fallos_borrado = []

            def limpiar_rango(rng, ruta, profundidad=0):
                nonlocal borradas
                if profundidad > 14:
                    fallos_borrado.append(f'{ruta}!{rng.Address}')
                    return
                try:
                    n = rng.Count
                    rng.ClearContents()
                    borradas += n
                except com_error:
                    # Celdas combinadas: partir por la mitad hasta nivel celda.
                    f0, c0 = rng.Row, rng.Column
                    f1, c1 = f0 + rng.Rows.Count - 1, c0 + rng.Columns.Count - 1
                    if f0 == f1 and c0 == c1:
                        fallos_borrado.append(f'{ruta}!{rng.Address}')
                        return
                    ws_a = rng.Worksheet
                    if f1 > f0:
                        medio = (f0 + f1) // 2
                        limpiar_rango(ws_a.Range(ws_a.Cells(f0, c0), ws_a.Cells(medio, c1)), ruta, profundidad + 1)
                        limpiar_rango(ws_a.Range(ws_a.Cells(medio + 1, c0), ws_a.Cells(f1, c1)), ruta, profundidad + 1)
                    else:
                        medio = (c0 + c1) // 2
                        limpiar_rango(ws_a.Range(ws_a.Cells(f0, c0), ws_a.Cells(f1, medio)), ruta, profundidad + 1)
                        limpiar_rango(ws_a.Range(ws_a.Cells(f0, medio + 1), ws_a.Cells(f1, c1)), ruta, profundidad + 1)

            # Res: quirúrgica (sus rótulos de estructura no se tocan).
            res = wb_mtc.Worksheets('Res')
            limpiar_rango(res.Range('C12'), 'Res')
            limpiar_rango(res.Range('T1:AD60'), 'Res')
            log['fases'].append('Res: C12 y T1:AD60 limpiados')
            hojas_limpiar = {'BD_', 'BD_t', 'BD_PR', 'BD_ENS', 'BD_MOLDE', 'TRAMO',
                             'GR_DB', 'LL_DB', 'HUM_DB', 'PR_DE_BD', 'PR_HU_BD',
                             'CBR_BD', 'LLs_DB', 'BD_GR', 'BD_LA_2', 'BD_HU_2',
                             'BD_PR_2', 'BD_CBR_2', 'Ge_DB', 'Pe_DB',
                             'CBR_CO_M_BD', 'CBR_CO_AI_BD', 'CBR_CO_DI_BD',
                             'CBR_CO_EX_BD', 'CBR_CO_PE_BD', 'BD_PR_PE', 'TRAMO_PE',
                             'Registro', 'coordenadas', 'cotasT_I', 'EVALUACION',
                             'CONTROL_GENERACION', 'Resumen'}
            for s in wb_mtc.Worksheets:
                if s.Name not in hojas_limpiar:
                    continue
                usada = s.UsedRange
                inicio = 2 if s.Name in ('BD_PR', 'BD_PR_PE', 'TRAMO', 'TRAMO_PE') else 3
                if usada.Row + usada.Rows.Count - 1 < inicio:
                    continue
                rango = s.Range(s.Cells(inicio, 1),
                                s.Cells(usada.Row + usada.Rows.Count - 1,
                                        usada.Column + usada.Columns.Count - 1))
                try:
                    constantes = rango.SpecialCells(2)  # xlCellTypeConstants
                except com_error:
                    continue
                for area in list(constantes.Areas):
                    limpiar_rango(area, s.Name)
            if fallos_borrado:
                log['avisos'].append(f'{len(fallos_borrado)} celdas combinadas con datos no borradas: {fallos_borrado[:10]}')
            log['constantes_borradas'] = borradas
            excel.CalculateFullRebuild()
            errores2 = {}
            for hoja in entradas + HOJAS_VERIFICAR:
                try:
                    ws = wb_mtc.Worksheets(hoja)
                except com_error:
                    continue
                usada = ws.UsedRange
                for fila in range(1, min(usada.Rows.Count, 120) + 1):
                    for col in range(1, min(usada.Columns.Count, 40) + 1):
                        val = ws.Cells(fila, col).Value
                        if isinstance(val, str) and any(e in val for e in ERRORES_DUROS):
                            errores2[f'{hoja}!{ws.Cells(fila, col).Address}'] = val
            log['errores_limpias'] = errores2
            wb_mtc.Save()
            log['fases'].append('limpieza aplicada y guardado final')
        log['pitchfamily_saneados'] = None

        # ---- Fase 9: enlaces externos ----------------------------------------
        # Las fórmulas del perfil apuntaban al propio FORMATO MTC (el libro [1]
        # de su sesión original): ChangeLink hacia el integrado las internaliza.
        # El resto de enlaces son herencia del original y se reportan.
        try:
            enlaces = list(wb_mtc.LinkSources(1) or [])
        except com_error:
            enlaces = []
        heredados = []
        for enlace in enlaces:
            base = str(enlace).rsplit('\\', 1)[-1]
            if base.lower().startswith('formato mtc'):
                try:
                    wb_mtc.ChangeLink(str(enlace), wb_mtc.FullName, 1)
                    log['fases'].append(f'enlace {base} internalizado')
                except com_error as exc:
                    log['avisos'].append(f'no se pudo internalizar {base}: '
                                         f'{exc.excepinfo[2] if exc.excepinfo else exc}')
            else:
                heredados.append(str(enlace))
        if heredados:
            log['avisos'].append('enlaces externos heredados del original: ' + ' | '.join(heredados))
        try:
            enlaces_finales = list(wb_mtc.LinkSources(1) or [])
        except com_error:
            enlaces_finales = []
        log['enlaces_externos_final'] = enlaces_finales
        if heredados or len(enlaces_finales) != len(enlaces):
            wb_mtc.Save()
        # El saneo del zip corre FUERA de COM (el lock del libro lo rompería):
        # se ejecuta tras el finally, cuando Excel ya liberó el archivo.

    except com_error as exc:
        log['errores'].append(f'COM: {exc}')
    finally:
        for wb in (wb_mtc, wb_perfil):
            try:
                if wb is not None:
                    wb.Close(SaveChanges=False)
            except (com_error, AttributeError):
                pass
        excel.Quit()
        shutil.rmtree(tmp, ignore_errors=True)

    # Última escritura, ya sin COM abierto: saneo del XML de dibujos para openpyxl.
    if DIR_SALIDA.exists():
        log['pitchfamily_saneados'] = sanear_dibujos(DIR_SALIDA)

    ok = not log['errores'] and not log.get('errores_con_datos') and \
        (args.no_limpiar or not log.get('errores_limpias'))
    DIR_LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({'ok': ok, 'hojas': log.get('hojas_copiadas'),
                      'vba': len(log.get('vba_importado', [])),
                      'errores_con_datos': log.get('errores_con_datos', {}),
                      'errores_limpios': log.get('errores_limpias', {}),
                      'san_pablo': log.get('san_pablo_hojas'),
                      'errores': log['errores']}, ensure_ascii=False)[:3000])
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
