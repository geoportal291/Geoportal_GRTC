import React from 'react';
import { render, screen } from '@testing-library/react';
import ResultadosBrevesModal from './ResultadosBrevesModal';
import { calcularResultados } from './ensayos.calculos.js';

jest.mock('./ensayos.calculos.js', () => ({ calcularResultados: jest.fn() }));
const ensayo = {
  nombre_ensayo: 'Proctor importado', resultado: {},
  config_calculos: { formula: 'proctor_mtc' }, datos_formulario: { volumen: 2145 },
  results_config: { groups: [{ data_source_key: 'results.proctor', fields: [
    { name: 'mds', label: 'MDS', digits: 3 }, { name: 'och', label: 'OCH', digits: 2 },
  ] }] },
};

beforeEach(() => calcularResultados.mockReset());

test('Resultado vacío importado calcula al vuelo y lee la estructura results del motor', () => {
  calcularResultados.mockReturnValue({ results: { proctor: { mds: 2.19, och: 6.32 } } });
  render(<ResultadosBrevesModal ensayo={ensayo} onClose={() => {}} />);
  expect(calcularResultados).toHaveBeenCalledWith(ensayo.config_calculos, ensayo.datos_formulario, undefined);
  expect(screen.getByText('2.190')).toBeTruthy();
  expect(screen.getByText('6.32')).toBeTruthy();
});

test.each([
  { results: { proctor: { mds: 2.19, och: 0 } } },
  { proctor: { mds: 2.19, och: 0 } },
])('Resultados persistidos con o sin envoltura results se muestran sin recalcular', (resultado) => {
  render(<ResultadosBrevesModal ensayo={{ ...ensayo, resultado }} onClose={() => {}} />);
  expect(calcularResultados).not.toHaveBeenCalled();
  expect(screen.getByText('2.190')).toBeTruthy();
  expect(screen.getByText('0.00')).toBeTruthy();
});

test('Un error al calcular se comunica en el modal', () => {
  calcularResultados.mockImplementation(() => { throw new Error('Fórmula inválida'); });
  render(<ResultadosBrevesModal ensayo={ensayo} onClose={() => {}} />);
  expect(screen.getByRole('alert').textContent).toContain('No se pudieron calcular');
});
