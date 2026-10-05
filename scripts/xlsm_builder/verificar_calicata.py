"""Regresión local del consolidado/fotos; no BD, red, Excel ni VBA."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'backend'/'python_worker'))
from calicata_completa_excel import generar
from openpyxl import load_workbook
from PIL import Image


class ConsolidadoTests(unittest.TestCase):
    def test_texto_no_ejecuta_formulas(self):
        with tempfile.TemporaryDirectory() as tmp:
            salida=Path(tmp)/'texto.xlsx'
            ficha={'meta':{'estrato':'=1+2','tramo_nombre':'=HYPERLINK("https://example.com","x")'},
                   'resultados':{'sucs':'=1+2','descripcion_geotecnica':'=1+2'}}
            generar({'meta':{'calicata':'=1+2'},'estratos':[ficha],
                     'ensayos':[{'codigo':'=1+2'}],
                     'fotos':[{'descripcion':'=1+2'}]},salida)
            wb=load_workbook(salida)
            self.assertEqual(wb['Resumen calicata']['B2'].data_type,'s')
            self.assertEqual(wb['Resumen calicata']['A6'].data_type,'s')
            self.assertEqual(wb['Estrato 1']['B18'].data_type,'s')
            self.assertEqual(wb['Estrato 1']['D9'].data_type,'s')
            self.assertEqual(wb['Ensayos incluidos']['B2'].data_type,'s')
            self.assertEqual(wb['Resumen calicata']['C6'].data_type,'f')
            wb.close()

    def test_estratos_fotos_y_contencion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            uploads=root/'uploads'
            uploads.mkdir()
            foto=uploads/'foto.png'
            Image.new('RGB',(100,80),'green').save(foto)
            exterior=root/'externa.png'
            Image.new('RGB',(100,80),'red').save(exterior)
            fichas=[{'meta':{'estrato':f'E{i}','profundidad':'0-1 m'},
                     'resultados':{'sucs':'GP','aashto':'A-1-a','proctor':{'mds':2,'och':8},'cbr':{'cbr_diseno':15}}} for i in (1,2)]
            salida=root/'calicata.xlsx'
            result=generar({'meta':{'calicata':'C-01'},'estratos':fichas,'fotos':[
                {'ruta_local':str(foto),'descripcion':'Dentro'},
                {'ruta_local':str(exterior),'descripcion':'Fuera'},
                {'url':'https://example.com/foto.png','descripcion':'Remota'}]},salida,str(uploads))
            self.assertEqual(result['estratos'],2)
            self.assertEqual(len(result['avisos']),2)
            wb=load_workbook(salida)
            self.assertIn('Estrato 1',wb.sheetnames)
            self.assertIn('Estrato 2',wb.sheetnames)
            self.assertEqual(wb['Resumen calicata']['C6'].value,"='Estrato 1'!B18")
            self.assertEqual(wb['Estrato 2']['B22'].value,2)
            self.assertEqual(len(wb['Fotografías']._images),1)
            wb.close()

            with ZipFile(salida) as archive:
                self.assertIsNone(archive.testzip())

    def test_vba_y_mapa(self):
        templates=Path(__file__).resolve().parents[2]/'backend'/'templates'
        with ZipFile(templates/'informe_equivalente_arena.xlsm') as donor:
            vba=donor.read('xl/vbaProject.bin')
        for key, count in [('cono_arena',18),('lwd',14)]:
            p=templates/f'informe_{key}.xlsm'
            with ZipFile(p) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(archive.read('xl/vbaProject.bin'),vba)
            wb=load_workbook(p,keep_vba=True)
            self.assertEqual(wb['_MAPA'].max_row,count+1)
            self.assertTrue(wb.calculation.fullCalcOnLoad)
            for _,cell,_,_ in wb['_MAPA'].iter_rows(min_row=2,values_only=True):
                self.assertNotEqual(wb['Reporte'][cell].data_type,'f')
            wb.vba_archive.close()
            wb.close()

if __name__=='__main__': unittest.main()
