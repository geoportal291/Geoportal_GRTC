import { buildKmlImportPoints } from './kmlImportPoints';

const point = (name, coordinates = [-72.3, -12.4]) => ({ properties: { name }, geometry: { type: 'Point', coordinates } });
test('normaliza y deduplica puntos sin incluir estratos ni campos editables', () => {
  const points = buildKmlImportPoints({ features: [point('Km 0+100'), point('100'), point('Calicata'), point('0+200', [999, -12])] }, '18L');
  expect(points).toHaveLength(1);
  expect(points[0].codigo).toBe('0+100');
  expect(points[0].zona_utm).toBe(18);
  expect(points[0].hemisferio_utm).toBe('S');
  expect(points[0]).not.toHaveProperty('estratos_perfil');
  expect(points[0]).not.toHaveProperty('estado');
});
test('conserva progresivas decimales en el formato admitido por el servidor', () => {
  const points = buildKmlImportPoints({ features: [point('Km 1+100.5')] }, '18L');
  expect(points[0].codigo).toBe('1+100.5');
});
test('rechaza una zona fuera de las zonas UTM admitidas', () => {
  expect(() => buildKmlImportPoints({ features: [point('100')] }, '10N')).toThrow('zona UTM');
});
