import React from 'react';
import { render, screen } from '@testing-library/react';
import CBRVariantePanel from './CBRVariantePanel';
import CamposGenerales from './secciones/CamposGenerales';
test('Inalterada presenta una muestra y no tres compactados', () => {
  render(<CBRVariantePanel data={{ general_fields: { variante_cbr: 'Inalterada' } }} onInputChange={() => {}} />);
  expect(screen.getByText('M1 · Muestra inalterada')).toBeTruthy();
  expect(screen.queryByText('M2 · Molde compactado')).toBeNull();
  expect(screen.getByLabelText('Condición de ensayo')).toBeTruthy();
});
test('Selector conserva el valor histórico desconocido', () => {
  render(<CamposGenerales seccion={{ titulo: 'CBR', campos: [{ key: 'variante_cbr', input_config: { control: 'select', options: ['Estándar', 'Anillo'] } }] }}
    data={{ 'general_fields.variante_cbr': 'Otro procedimiento' }} onInputChange={() => {}} resultados={{}} />);
  expect(screen.getByText('Otro procedimiento (valor guardado)')).toBeTruthy();
  expect(screen.getByRole('combobox').value).toBe('Otro procedimiento');
});
test('Informe sólo resultados muestra certificado, unidades y coeficientes sin inputs', () => {
  render(<CBRVariantePanel soloResultados data={{ general_fields: {
    variante_cbr: 'A25', calibracion_tipo: 'polynomial_lb', certificado_calibracion: 'CERT-2026-12',
    area_piston_cm2: 19.3, carga_patron_01: 70.31, carga_patron_02: 105.46,
    anillo_a: 0.01, anillo_b: 2, anillo_c: 0, anillo_escala: 0.001,
  } }} />);
  expect(screen.getByText(/CERT-2026-12/)).toBeTruthy();
  expect(screen.getByText(/Área pistón: 19.3 cm²/)).toBeTruthy();
  expect(screen.getByText(/70.31 \/ 105.46 kgf\/cm²/)).toBeTruthy();
  expect(screen.getByText(/escala de lectura = 0.001/)).toBeTruthy();
  expect(screen.queryByRole('textbox')).toBeNull();
  expect(screen.queryByRole('spinbutton')).toBeNull();
});
