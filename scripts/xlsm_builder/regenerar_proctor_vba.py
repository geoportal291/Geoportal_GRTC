"""Empaqueta SOLO Proctor desde base XLSX + VBA donante, sin Excel ni registro.

No ejecuta código VBA. Conserva bytes de las partes base salvo tipos,
relación VBA y codeNames necesarios para el proyecto conservado.
"""
import argparse
import copy
import hashlib
import os
import posixpath
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E

MAIN = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
DOC = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
CT = 'http://schemas.openxmlformats.org/package/2006/content-types'
VBA = 'xl/vbaProject.bin'

def serializar(root):
    return E.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)

def parsear(data):
    return E.fromstring(data, E.XMLParser(resolve_entities=False, no_network=True))

def hojas(book, rels):
    targets = {r.get('Id'): r.get('Target') for r in rels}
    result = {}
    for sheet in book.find(f'{{{MAIN}}}sheets'):
        target = targets[sheet.get(f'{{{DOC}}}id')]
        path = target.lstrip('/') if target.startswith('/') else posixpath.normpath('xl/' + target)
        if not path.startswith('xl/worksheets/'):
            raise ValueError('Sólo se admiten hojas internas XLSX')
        result[sheet.get('name')] = path
    return result

def partes_vba(donante):
    """Proyecto y relaciones internas de firma; nunca conexiones externas."""
    result = {}; pending = [VBA]
    while pending:
        part = pending.pop()
        if part in result:
            continue
        if not part.startswith('xl/vbaProject') or '..' in part.split('/'):
            raise ValueError('Parte ajena al proyecto VBA: ' + part)
        result[part] = donante.read(part)
        relpath = posixpath.join(posixpath.dirname(part), '_rels', posixpath.basename(part) + '.rels')
        if relpath in donante.namelist():
            result[relpath] = donante.read(relpath)
            for rel in parsear(result[relpath]):
                if rel.get('TargetMode') == 'External':
                    raise ValueError('Relación externa VBA no admitida')
                target = rel.get('Target', '')
                pending.append(target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join(posixpath.dirname(part), target)))
    return result

def generar(base, donante, salida, vba_sha256):
    base, donante, salida = map(lambda p: Path(p).resolve(), (base, donante, salida))
    if salida in (base, donante):
        raise ValueError('Salida no puede sobrescribir base/donante; use respaldo donante explícito')
    if base.suffix.lower() != '.xlsx' or donante.suffix.lower() != '.xlsm' or salida.suffix.lower() != '.xlsm':
        raise ValueError('Se requieren base XLSX, donante XLSM y salida XLSM')
    if len(vba_sha256) != 64 or any(c not in '0123456789abcdef' for c in vba_sha256.lower()):
        raise ValueError('Hash SHA256 VBA inválido')
    temporary = None
    try:
        with ZipFile(base) as src, ZipFile(donante) as old:
            if any(len(z.namelist()) != len(set(z.namelist())) for z in (src,old)):
                raise ValueError('ZIP origen contiene partes duplicadas')
            if src.testzip() is not None or old.testzip() is not None:
                raise ValueError('ZIP origen dañado')
            if VBA in src.namelist():
                raise ValueError('Base debe ser XLSX sin VBA')
            vba = partes_vba(old)
            actual_hash = hashlib.sha256(vba[VBA]).hexdigest()
            if actual_hash != vba_sha256.lower():
                raise ValueError('Hash VBA donante no coincide con el esperado')
            wb = parsear(src.read('xl/workbook.xml')); owb = parsear(old.read('xl/workbook.xml'))
            rels = parsear(src.read('xl/_rels/workbook.xml.rels')); orels = parsear(old.read('xl/_rels/workbook.xml.rels'))
            bp, op = hojas(wb, rels), hojas(owb, orels)
            if set(bp) != set(op) or not {'Reporte', '_MAPA', '_DATOS', '_GRAFICOS'}.issubset(bp):
                raise ValueError('Base/donante deben tener las mismas hojas Proctor')
            # Evita aplicar este helper a otro ensayo con hojas homónimas.
            mapa = src.read(bp['_MAPA'])
            if b'datos.general_fields.retenido_n4' not in mapa or b'datos.general_fields.metodo_especificado' not in mapa:
                raise ValueError('Base no contiene el contrato Proctor ABC')
            edited = {}
            for name, path in bp.items():
                root = parsear(src.read(path)); oldroot = parsear(old.read(op[name]))
                oldprop = oldroot.find(f'{{{MAIN}}}sheetPr')
                if oldprop is not None and oldprop.get('codeName'):
                    prop = root.find(f'{{{MAIN}}}sheetPr')
                    if prop is None:
                        prop = E.Element(f'{{{MAIN}}}sheetPr'); root.insert(0, prop)
                    prop.set('codeName', oldprop.get('codeName')); edited[path] = serializar(root)
            oldprop = owb.find(f'{{{MAIN}}}workbookPr')
            if oldprop is not None and oldprop.get('codeName'):
                prop = wb.find(f'{{{MAIN}}}workbookPr')
                if prop is None:
                    prop = E.Element(f'{{{MAIN}}}workbookPr'); wb.insert(0, prop)
                prop.set('codeName', oldprop.get('codeName'))
            vb_rels = [r for r in orels if r.get('Type') == 'http://schemas.microsoft.com/office/2006/relationships/vbaProject']
            if len(vb_rels) != 1 or vb_rels[0].get('TargetMode') == 'External':
                raise ValueError('Se requiere una relación VBA interna única')
            ids = {r.get('Id') for r in rels}; rid = 'rIdGRTCProctorVBA'
            while rid in ids:
                rid += '_'
            rel = copy.deepcopy(vb_rels[0]); rel.set('Id', rid); rel.set('Target', 'vbaProject.bin'); rels.append(rel)
            types = parsear(src.read('[Content_Types].xml'))
            for node in types:
                if node.get('PartName') == '/xl/workbook.xml':
                    node.set('ContentType', 'application/vnd.ms-excel.sheet.macroEnabled.main+xml')
            for node in parsear(old.read('[Content_Types].xml')):
                if node.get('PartName', '').lstrip('/') in vba or (node.get('Extension') == 'bin' and 'vba' in node.get('ContentType', '').lower()):
                    if not any(n.attrib == node.attrib for n in types):
                        types.append(copy.deepcopy(node))
            edited.update({'xl/workbook.xml': serializar(wb), 'xl/_rels/workbook.xml.rels': serializar(rels), '[Content_Types].xml': serializar(types)})
            salida.parent.mkdir(parents=True, exist_ok=True)
            fd, name = tempfile.mkstemp(prefix='.proctor-', suffix='.xlsm', dir=salida.parent)
            os.close(fd); temporary = Path(name)
            with ZipFile(temporary, 'w', ZIP_DEFLATED) as target:
                for part in src.infolist():
                    target.writestr(copy.copy(part), edited.get(part.filename, src.read(part.filename)))
                for name, data in vba.items():
                    target.writestr(copy.copy(old.getinfo(name)), data)
            with ZipFile(temporary) as target:
                if target.testzip() is not None or target.read(VBA) != vba[VBA]:
                    raise ValueError('Validación ZIP/VBA de salida falló')
                for name in src.namelist():
                    if name not in edited and target.read(name) != src.read(name):
                        raise ValueError('Parte base alterada fuera del alcance: ' + name)
            with temporary.open('r+b') as f:
                os.fsync(f.fileno())
        os.replace(temporary, salida); temporary = None
        return {'salida': str(salida), 'vba_sha256': actual_hash, 'sha256': hashlib.sha256(salida.read_bytes()).hexdigest()}
    finally:
        if temporary is not None and temporary.is_file():
            temporary.unlink()

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base', required=True); ap.add_argument('--donante', required=True)
    ap.add_argument('--salida', required=True); ap.add_argument('--vba-sha256', required=True)
    args = ap.parse_args()
    import json
    print(json.dumps(generar(args.base, args.donante, args.salida, args.vba_sha256)))

if __name__ == '__main__':
    main()
