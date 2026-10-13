"""Pruebas del empaquetado Proctor aislado; usa copias, nunca plantillas vigentes."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import regenerar_proctor_vba as R

ROOT = Path(__file__).resolve().parents[2]

class RegenerarProctorVBATests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='test-proctor-vba-')
        self.path = Path(self.tmp.name)
        self.base = self.path/'base.xlsx'; self.donor = self.path/'donante.xlsm'
        self.base.write_bytes((ROOT/'backend/templates/base/base_proctor.xlsx').read_bytes())
        self.donor.write_bytes((ROOT/'backend/templates/informe_proctor.xlsm').read_bytes())
        self.output = self.path/'resultado.xlsm'
        with ZipFile(self.donor) as z:
            self.sha = hashlib.sha256(z.read(R.VBA)).hexdigest()
        self.inputs = [p.read_bytes() for p in (self.base, self.donor)]

    def tearDown(self):
        self.assertEqual(self.inputs, [p.read_bytes() for p in (self.base, self.donor)])
        self.tmp.cleanup()

    def test_hash_zip_y_partes_base_preservadas(self):
        report = R.generar(self.base, self.donor, self.output, self.sha)
        self.assertEqual(report['vba_sha256'], self.sha)
        second = R.generar(self.base, self.donor, self.path/'segundo.xlsm', self.sha)
        self.assertEqual(report['sha256'], second['sha256'], 'Artefacto reproducible con los mismos insumos')
        with ZipFile(self.base) as base, ZipFile(self.donor) as donor, ZipFile(self.output) as out:
            self.assertIsNone(out.testzip())
            self.assertEqual(out.read(R.VBA), donor.read(R.VBA))
            self.assertEqual(len(out.namelist()), len(set(out.namelist())))
            for part in base.namelist():
                if part not in ('[Content_Types].xml', 'xl/workbook.xml', 'xl/_rels/workbook.xml.rels') and not part.startswith('xl/worksheets/'):
                    self.assertEqual(out.read(part), base.read(part), part)
            for part in base.namelist():
                if part.startswith('xl/worksheets/') and part.endswith('.xml'):
                    a = R.parsear(base.read(part)); b = R.parsear(out.read(part))
                    for root in (a,b):
                        prop = root.find(f'{{{R.MAIN}}}sheetPr')
                        if prop is not None:
                            prop.attrib.pop('codeName', None)
                            if not prop.attrib and not len(prop):root.remove(prop)
                    self.assertEqual(R.serializar(a), R.serializar(b), part)

    def test_hash_incorrecto_no_sustituye_salida(self):
        self.output.write_bytes(b'SALIDA EXISTENTE')
        with self.assertRaisesRegex(ValueError, 'Hash VBA donante'):
            R.generar(self.base, self.donor, self.output, '0'*64)
        self.assertEqual(self.output.read_bytes(), b'SALIDA EXISTENTE')

    def test_no_sobrescribe_donante(self):
        with self.assertRaisesRegex(ValueError, 'sobrescribir'):
            R.generar(self.base, self.donor, self.donor, self.sha)

    def test_fallo_atomic_preserva_salida_y_limpia_temporal(self):
        self.output.write_bytes(b'SALIDA EXISTENTE')
        with mock.patch.object(R.os, 'replace', side_effect=OSError('fallo simulado')):
            with self.assertRaises(OSError):
                R.generar(self.base, self.donor, self.output, self.sha)
        self.assertEqual(self.output.read_bytes(), b'SALIDA EXISTENTE')
        self.assertEqual(list(self.path.glob('.proctor-*')), [])

if __name__ == '__main__':
    unittest.main()
