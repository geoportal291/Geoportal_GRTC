# -*- coding: utf-8 -*-
"""Regresión del CONSTRUCTOR Proctor (nunca modifica las plantillas vigentes).

Ejecutar:
  python -m unittest scripts/xlsm_builder/test_construir_proctor.py -v
  $env:PROCTOR_TEST_EXCEL="1"; python -m unittest scripts/xlsm_builder/test_construir_proctor.py -v

La opción COM prueba una copia temporal .xlsx PRE-VBA, no informe_proctor.xlsm.
"""
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_proctor


class ConstructorProctorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="test-constructor-proctor-")
        cls.archivo = Path(cls.tmp.name) / "proctor-temporal-pre-vba.xlsx"
        with mock.patch.object(construir_proctor, "SALIDA", str(cls.archivo)):
            construir_proctor.construir()
        cls.wb = load_workbook(cls.archivo, data_only=False)

    @classmethod
    def tearDownClass(cls):
        cls.wb.close()
        cls.tmp.cleanup()

    def test_mapa_sin_colisiones_de_rotulos(self):
        ws = self.wb["Reporte"]
        mapa = {ruta: ref for ruta, ref, _, _ in
                self.wb["_MAPA"].iter_rows(min_row=2, values_only=True)}
        self.assertEqual(mapa["datos.general_fields.retenido_3_4"], "I45")
        self.assertIn("3/4", ws["G45"].value)
        self.assertNotEqual(ws["I45"].value, ws["G45"].value)
        self.assertIn("capas", ws["G46"].value.lower())
        self.assertTrue(ws["I46"].value.startswith("="))
        self.assertIn("Tamiz", ws["G47"].value)
        self.assertTrue(ws["I47"].value.startswith("="))
        self.assertEqual(len(ws._charts), 1)

    def test_validaciones_equipo_y_muestras_estrictas(self):
        ws = self.wb["Reporte"]
        self.assertNotIn("2124", ws["B26"].value)
        self.assertIn('ISNUMBER($I$17)', ws["B26"].value)
        self.assertIn("ISNUMBER", ws["B25"].value)
        self.assertIn("ISNUMBER", ws["B36"].value)
        self.assertIn("ISNUMBER", ws["B38"].value)
        self.assertIn("$P$46", self.wb["_DATOS"]["F1"].value)
        self.assertIn("ABS($E$17", ws["N46"].value)
        self.assertIn("0.00001", ws["O46"].value)
        self.assertIn('K46=""', ws["L46"].value)
        self.assertIn("MIN(C45,E45,I45)", ws["L46"].value)
        self.assertIn("I45=30", ws["L46"].value)

    def test_cubica_sin_respaldo_ni_extrapolacion(self):
        d = self.wb["_DATOS"]
        for c in ("F1", "F2", "F3", "G1"):
            self.assertIn("LINEST(", d[c].value)
        for c in ("F8", "F9", "F10", "F11", "F12"):
            self.assertIsNone(d[c].value)
        self.assertIn("COUNT($I$3:$I$203)<>201", d["F6"].value)
        self.assertIn("$F$6>1", d["G4"].value)
        self.assertIn("$F$6<201", d["G4"].value)
        self.assertIn("$F$7>MIN($A$3:$A$6)", d["G4"].value)
        self.assertIn("$F$7<MAX($A$3:$A$6)", d["G4"].value)
        self.assertEqual(d["F4"].value, '=IF($G$4=1,$F$7,"")')
        self.assertEqual(d["F5"].value, '=IF($G$4=1,INDEX($I$3:$I$203,$F$6),"")')
        self.assertTrue(d["I203"].value.startswith("=IF("))

    @unittest.skipUnless(os.environ.get("PROCTOR_TEST_EXCEL") == "1",
                         "COM opcional: fijar PROCTOR_TEST_EXCEL=1")
    def test_excel_nativo_calculo_y_rechazos(self):
        import win32com.client

        excel = win32com.client.DispatchEx("Excel.Application")
        excel.Visible = False
        excel.DisplayAlerts = False
        excel.EnableEvents = False
        book = None
        try:
            book = excel.Workbooks.Open(str(self.archivo.resolve()), UpdateLinks=0,
                                        ReadOnly=True, AddToMru=False)
            ws = book.Worksheets("Reporte")
            ws.Range("E17").Value = 10.16
            ws.Range("G17").Value = 12
            ws.Range("C18").Value = 25
            ws.Range("E18").Value = 5
            ws.Range("G18").Value = 10
            ws.Range("C45").Value = 10
            ws.Range("E45").Value = 5
            ws.Range("I45").Value = 2
            ws.Range("C46").Value = "Automatico"
            volume = round(math.pi * 10.16 ** 2 * 12 / 4, 1)
            for i, (col, hum, dens) in enumerate(
                    zip("BDFH", (6, 8, 10, 12), (1.72, 1.82, 1.90, 1.84)), 1):
                ws.Range(f"{col}22").Value = 5000
                ws.Range(f"{col}23").Value = 5000 + volume * dens * (1 + hum / 100)
                ws.Range(f"{col}32").Value = f"C{i}"
                ws.Range(f"{col}33").Value = 20
                ws.Range(f"{col}34").Value = 120 + hum
                ws.Range(f"{col}35").Value = 120
            excel.CalculateFullRebuild()
            self.assertEqual(ws.Range("E46").Value, "A")
            mds = ws.Range("B41").Value
            och = ws.Range("B42").Value
            self.assertIsInstance(mds, (int, float))
            self.assertIsInstance(och, (int, float))
            self.assertGreater(mds, 1.90)
            self.assertLess(mds, 1.95)
            self.assertGreater(och, 9)
            self.assertLess(och, 11)
            print(f"Excel COM temporal: A, MDS={mds:.5f}, OCH={och:.4f}%")

            # Un mismo vector de humedades/densidades bajo moldes A/B/C
            # debe dar la misma curva, sin cambiar escala de unidades.
            for metodo, retenidos, diametro, golpes in (
                ("B", (35, 15, 4), 10.16, 25),
                ("C", (45, 30, 20), 15.24, 56),
            ):
                ws.Range("C45").Value = retenidos[0]
                ws.Range("E45").Value = retenidos[1]
                ws.Range("I45").Value = retenidos[2]
                ws.Range("E17").Value = diametro
                ws.Range("C18").Value = golpes
                volumen_metodo = round(math.pi * diametro ** 2 * 12 / 4, 1)
                for col, hum, dens in zip(
                        "BDFH", (6, 8, 10, 12), (1.72, 1.82, 1.90, 1.84)):
                    ws.Range(f"{col}23").Value = 5000 + volumen_metodo * dens * (1 + hum / 100)
                excel.CalculateFullRebuild()
                self.assertEqual(ws.Range("E46").Value, metodo)
                self.assertAlmostEqual(ws.Range("B41").Value, mds, places=4)
                self.assertAlmostEqual(ws.Range("B42").Value, och, places=4)
                print(f"Excel COM temporal: {metodo}, MDS={ws.Range('B41').Value:.5f}, "
                      f"OCH={ws.Range('B42').Value:.4f}%")

            # A/B golpean 25 veces y C 56; con energía errónea no hay MDS.
            ws.Range("C18").Value = 25
            excel.CalculateFullRebuild()
            self.assertEqual(ws.Range("B41").Value or "", "")
            ws.Range("C18").Value = 56

            # Regresar al método A y a las masas originales.
            ws.Range("C45").Value = 10
            ws.Range("E45").Value = 5
            ws.Range("I45").Value = 2
            ws.Range("E17").Value = 10.16
            ws.Range("C18").Value = 25
            for col, hum, dens in zip(
                    "BDFH", (6, 8, 10, 12), (1.72, 1.82, 1.90, 1.84)):
                ws.Range(f"{col}23").Value = 5000 + volume * dens * (1 + hum / 100)

            # Umbral 30 %, valor fuera de 0-100 y método no guardado.
            for ref, value in (("I45", 30), ("I45", 31)):
                ws.Range(ref).Value = value
                excel.CalculateFullRebuild()
                self.assertEqual(ws.Range("E46").Value or "", "")
                self.assertEqual(ws.Range("B41").Value or "", "")
            ws.Range("I45").Value = 5
            ws.Range("C45").Value = 101
            excel.CalculateFullRebuild()
            self.assertEqual(ws.Range("E46").Value or "", "")
            ws.Range("C45").Value = 10
            ws.Range("C46").Value = ""
            excel.CalculateFullRebuild()
            self.assertEqual(ws.Range("E46").Value or "", "")
            ws.Range("C46").Value = "Automatico"

            # Humedad físicamente imposible o repetida: prohibir MDS/OCH.
            ws.Range("B34").Value = 100  # menor que cápsula+seco = 120
            excel.CalculateFullRebuild()
            self.assertEqual(ws.Range("B41").Value or "", "")
            ws.Range("B34").Value = 126
            ws.Range("D34").Value = 126  # repite humedad de la primera probeta
            excel.CalculateFullRebuild()
            self.assertEqual(ws.Range("B41").Value or "", "")
            ws.Range("D34").Value = 128

            # Una curva creciente tiene máximo en el borde, no OCH válida.
            for col, hum, dens in zip(
                    "BDFH", (6, 8, 10, 12), (1.72, 1.78, 1.84, 1.90)):
                ws.Range(f"{col}23").Value = 5000 + volume * dens * (1 + hum / 100)
            excel.CalculateFullRebuild()
            self.assertEqual(ws.Range("B41").Value or "", "")
            self.assertEqual(ws.Range("B42").Value or "", "")

            # Sin cuatro probetas no hay MDS/OCH ni respaldo cuadrático.
            ws.Range("H35").Value = ""
            excel.CalculateFullRebuild()
            self.assertEqual(ws.Range("B41").Value or "", "")
            self.assertEqual(ws.Range("B42").Value or "", "")
            ws.Range("H35").Value = 120
            ws.Range("E17").Value = ""
            excel.CalculateFullRebuild()
            self.assertEqual(ws.Range("B26").Value or "", "")
            self.assertEqual(ws.Range("B41").Value or "", "")
        finally:
            if book is not None:
                book.Close(SaveChanges=False)
            excel.Quit()


if __name__ == "__main__":
    unittest.main()
