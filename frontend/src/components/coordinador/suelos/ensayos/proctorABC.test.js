import { evaluarProctorABC } from './proctorABC';
import { calcularResultados } from './ensayos.calculos';

test.each([
  [20, 15, 5, 'A', 25, 101.6, 4.75],
  [21, 20, 5, 'B', 25, 101.6, 9.5],
  [40, 21, 29.9, '', '', '', ''], // acumulados incoherentes
  [50, 40, 29.9, 'C', 56, 152.4, 19],
])('Método y procedimiento por gradación %s/%s/%s', (n4, r38, r34, metodo, golpes, diametro, tamiz) => {
  const result = evaluarProctorABC(n4, r38, r34, 'Automatico');
  expect(result.metodo).toBe(metodo); expect(result.golpes).toBe(golpes);
  expect(result.diametro_mm).toBe(diametro); expect(result.tamiz_mm).toBe(tamiz);
});
test.each([null, undefined, '', -1, 101, NaN])('No asigna método con dato inválido %s', (value) => {
  expect(evaluarProctorABC(value, 10, 5).metodo).toBe('');
});
test('No asigna C al superar 30% o en frontera 30%', () => {
  expect(evaluarProctorABC(50, 40, 31).metodo).toBe('');
  expect(evaluarProctorABC(50, 40, 30).advertencia).toContain('igual a 30%');
});
test('Respeta B/C especificados compatibles y rechaza A incompatible', () => {
  expect(evaluarProctorABC(10, 5, 2, 'B').metodo).toBe('B');
  expect(evaluarProctorABC(10, 5, 2, 'C').metodo).toBe('C');
  expect(evaluarProctorABC(40, 25, 5, 'A').metodo).toBe('');
  expect(evaluarProctorABC(10, 5, 2, 'histórico').metodo).toBe('');
});
test('No supone Automático cuando falta la selección guardada', () => {
  expect(evaluarProctorABC(10, 5, 2).metodo).toBe('');
  expect(evaluarProctorABC(10, 5, 2, '').metodo).toBe('');
  expect(evaluarProctorABC(10, 5, 2, 'Automatico').metodo).toBe('A');
});
test('Motor preserva ausencia histórica y procesa campos planos sin convertir método C a cero', () => {
  const config = { 'results.base': '= 1 + 1' };
  const table = { procedimiento_proctor_abc: true };
  expect(calcularResultados(config, {}, table).results.proctor_abc.metodo).toBe('');
  expect(calcularResultados(config, { 'general_fields.retenido_n4': 10,
    'general_fields.retenido_3_8': 5, 'general_fields.retenido_3_4': 2,
    'general_fields.metodo_especificado': 'C' }, table).results.proctor_abc.metodo).toBe('C');
});
