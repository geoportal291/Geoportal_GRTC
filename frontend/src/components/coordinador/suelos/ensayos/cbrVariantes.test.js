import { calcularCBRVariante, esVarianteCBR, PENETRACIONES_CBR } from './cbrVariantes';
import { calcularResultados } from './ensayos.calculos';
const base = () => ({ general_fields: { variante_cbr: 'Inalterada', calibracion_tipo: 'direct_kg',
  certificado_calibracion: 'Certificado-prueba', area_piston_cm2: 1, carga_patron_01: 100, carga_patron_02: 200 },
  tables: { cbr_variante_moldes: { m1: { condicion: 'NO SATURADO', diametro_cm: 10, altura_util_cm: 10,
    peso_molde: 100, peso_molde_suelo_antes: 1700, peso_molde_suelo_despues: 1800,
    tara_antes: 10, humedo_antes: 120, seco_antes: 110, tara_despues: 10, humedo_despues: 130, seco_despues: 110,
    correccion_origen_mm: 0 } }, cbr_variante_expansion: { h0: { m1_mm: 0 }, h96: { m1_mm: 2 } },
    cbr_variante_penetracion: Object.fromEntries(PENETRACIONES_CBR.map((x, i) => [`p${i}`, { m1_dial: x / 2.54 * 100 }])) } });

test('Inalterada una muestra: cargas directas, humedades, volumen expandido y adopción', () => {
  const result = calcularCBRVariante(base());
  expect(Object.keys(result.moldes)).toEqual(['m1']);
  expect(result.moldes.m1.antes.humedad).toBe(10);
  expect(result.moldes.m1.despues.humedad).toBe(20);
  expect(result.moldes.m1.expansion).toBe(2);
  expect(result.moldes.m1.volumen_despues / result.moldes.m1.volumen).toBeCloseTo(1.02);
  expect(result.moldes.m1.cbr_adoptado).toBeCloseTo(100);
  expect(result.moldes.m1.compactacion).toBeNull();
});
test.each(['Anillo', 'A25'])('%s calibra lbf con certificado sin usar constantes históricas', (variante) => {
  const data = base(); Object.assign(data.general_fields, { variante_cbr: variante,
    calibracion_tipo: variante === 'Anillo' ? 'linear_lb' : 'polynomial_lb', anillo_a: 0.01, anillo_b: 2, anillo_c: 0, anillo_escala: 0.5 });
  const m = calcularCBRVariante(data).moldes.m1;
  const x = 100 * 0.5;
  expect(m.curva[4].esfuerzo).toBeCloseTo((variante === 'Anillo' ? 2 * x : 0.01 * x * x + 2 * x) * 0.453592);
});
test.each([null, '', false, true, -1, 0, Infinity])('Área inválida %s no produce resultados', (value) => {
  const data = base(); data.general_fields.area_piston_cm2 = value;
  expect(calcularCBRVariante(data).moldes.m1.cbr_adoptado).toBeNull();
});
test('Carga negativa, certificado faltante y procedimiento incompatible bloqueados', () => {
  const data = base(); data.general_fields.certificado_calibracion = '';
  expect(calcularCBRVariante(data).moldes.m1.cbr_01).toBeNull();
  Object.assign(data.general_fields, { variante_cbr: 'Anillo', certificado_calibracion: 'Cert', calibracion_tipo: 'linear_lb', anillo_b: 0, anillo_c: -1, anillo_escala: 1 });
  expect(calcularCBRVariante(data).advertencias.join(' ')).toContain('negativas');
  data.general_fields.anillo_b = 10;
  expect(calcularCBRVariante(data).moldes.m1.cbr_adoptado).toBeNull();
  data.general_fields.calibracion_tipo = 'direct_kg';
  expect(calcularCBRVariante(data).moldes.m1.cbr_adoptado).toBeNull();
});
test('Origen negativo y falta de datos no extrapolan y emiten aviso', () => {
  const data = base(); data.tables.cbr_variante_moldes.m1.correccion_origen_mm = -1;
  const m = calcularCBRVariante(data).moldes.m1;
  expect(m.cbr_adoptado).toBeNull(); expect(m.advertencia).toContain('no negativa');
  data.tables.cbr_variante_moldes.m1.correccion_origen_mm = 20;
  expect(calcularCBRVariante(data).moldes.m1.cbr_01).toBeNull();
});
test('CBR 0.2 mayor requiere repetición explícita', () => {
  const data = base(); data.tables.cbr_variante_penetracion.p7.m1_dial = 300;
  expect(calcularCBRVariante(data).moldes.m1.cbr_adoptado).toBeNull();
  data.tables.cbr_variante_moldes.m1.repeticion_confirmada = 'Si';
  expect(calcularCBRVariante(data).moldes.m1.cbr_adoptado).toBe(150);
});
test('Variante desconocida no cae a estándar; campos planos compatibles', () => {
  expect(esVarianteCBR({ general_fields: { variante_cbr: 'Histórica desconocida' } })).toBe(true);
  expect(calcularCBRVariante({ general_fields: { variante_cbr: 'Desconocida' } }).advertencias[0]).toContain('no reconocida');
  const data = base(); data['general_fields.variante_cbr'] = 'Estándar';
  const res = calcularResultados({ 'results.old': '= 1' }, data, { procedimiento_cbr_variantes: true });
  expect(res.results.cbr_variante.variante).toBe('inalterada');
  expect(res.results.old).toBeUndefined();
});
