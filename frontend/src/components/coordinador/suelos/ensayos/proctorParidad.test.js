import { proctorMtc } from './ensayos.calculos';
import { evaluarProctorABC } from './proctorABC';

// Contrato de comparación provisional entre tres salidas; no sustituye la
// aceptación del laboratorio ni presupone el caso normativo 30% exacto.
describe('Proctor MTC: curvas sin datos supuestos', () => {
  test('cuatro probetas producen MDS/OCH dentro del intervalo medido', () => {
    const curva = proctorMtc([6, 8, 10, 12], [1.72, 1.82, 1.90, 1.84]);
    expect(curva.error).toBeUndefined();
    expect(curva.metodo).toBe('cubica_mtc');
    expect(curva.x).toBeGreaterThan(10);
    expect(curva.x).toBeLessThan(12);
    // Misma malla de 201 nodos con que Excel COM validó el maestro ABC.
    expect(curva.x).toBeCloseTo(10.386, 3);
    expect(curva.y).toBeGreaterThan(1.9);
    expect(curva.y).toBeLessThan(1.91);
    expect(curva.y).toBeCloseTo(1.903, 3);
    expect(curva.puntos).toHaveLength(21);
  });

  test.each([
    [[6, 8, 10], [1.72, 1.82, 1.9]],
    [[6, 8, 10, 12], [1.72, 1.82, null, 1.84]],
    [[6, 8, 10, 12], [1.72, 1.82, '', 1.84]],
    [[6, 8, 10, 12], [1.72, 1.82, 0, 1.84]],
    [[6, 8, 8, 12], [1.72, 1.82, 1.9, 1.84]],
    [[6, 8, 10, 12], [1.72, 1.82, false, 1.84]],
    [[6, 8, 10, 12], [1.72, -0.1, 1.9, 1.84]],
    [[6, 8, 10, 12], [1.72, 1.82, 1.9, 2.0]],
  ])('sin MDS/OCH si el ensayo está incompleto o no encierra un máximo: %j', (humedades, densidades) => {
    const curva = proctorMtc(humedades, densidades);
    expect(curva.x).toBeNull();
    expect(curva.y).toBeNull();
    expect(curva.error).toBeTruthy();
    expect(curva.puntos).toEqual([]);
  });
});

describe('Proctor método ABC: frontera normativa no aprobada', () => {
  test('30% exacto no inventa un método', () => {
    const respuesta = evaluarProctorABC(60, 50, 30, 'Automatico');
    expect(respuesta.metodo).toBe('');
    expect(respuesta.advertencia).toContain('igual a 30%');
  });
});
