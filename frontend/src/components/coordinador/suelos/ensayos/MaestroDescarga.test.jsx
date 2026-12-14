import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import axios from 'axios';
import MaestroDescarga from './MaestroDescarga';
jest.mock('axios', () => ({ __esModule: true, default: { get: jest.fn() } }));
jest.mock('../../../../data/contexts/AuthContext', () => ({ useAuth: () => ({
  API_URL: '', selectedProjectId: 1, getAuthHeaders: () => ({ Authorization: 'Bearer test' }),
}) }));

beforeEach(() => {
  global.TextDecoder = require('util').TextDecoder;
  axios.get.mockReset();
});

test('Proyecto completo no envía tramo y requiere revisar avisos antes descargar', async () => {
  const resumen = { calicatas: 2, ensayos: 3, total_avisos: 1, avisos: ['Ensayo pendiente'] };
  axios.get.mockResolvedValue({ data: new Blob(['xlsm']), headers: {
    'x-maestro-resumen': Buffer.from(JSON.stringify(resumen)).toString('base64'),
  } });
  render(<MaestroDescarga />);
  fireEvent.click(screen.getByText('Preparar Excel maestro'));
  await screen.findByText('Ensayo pendiente');
  expect(axios.get.mock.calls[0][1].params).toEqual({});
  expect(screen.getByText('Descargar con los avisos indicados')).toBeTruthy();
});

test('Sin resumen bloquea descarga y presenta error', async () => {
  axios.get.mockResolvedValue({ data: new Blob(['xlsm']), headers: {} });
  render(<MaestroDescarga tramoId={7} />);
  fireEvent.click(screen.getByText('Preparar Excel maestro'));
  await waitFor(() => expect(screen.getByRole('alert').textContent).toContain('No se recibió el resumen'));
  expect(axios.get.mock.calls[0][1].params).toEqual({ tramoId: 7 });
  expect(screen.queryByText('Descargar maestro')).toBeNull();
});

test('Avisos de datos faltantes con todos los ensayos integrados no indican pérdida de ensayos', async () => {
  const resumen = { calicatas: 66, ensayos: 66, integrados: 66, omitidos: 0,
    tipos_pendientes: [], total_avisos: 1, avisos: ['Coordenadas UTM faltantes'] };
  axios.get.mockResolvedValue({ data: new Blob(['xlsm']), headers: {
    'x-maestro-resumen': Buffer.from(JSON.stringify(resumen)).toString('base64'),
  } });
  render(<MaestroDescarga tramoId={6759} />);
  fireEvent.click(screen.getByText('Preparar Excel maestro'));
  await screen.findByText('Coordenadas UTM faltantes');
  expect(screen.getByText('Ensayos integrados en el maestro: 66.')).toBeTruthy();
  expect(screen.getByText('Registros omitidos: 0.')).toBeTruthy();
  expect(screen.queryByText(/Hay ensayos omitidos/)).toBeNull();
  expect(screen.queryByText(/no representa paridad completa/)).toBeNull();
  expect(screen.getByText('La generación del archivo no verifica la ejecución de macros en Excel.')).toBeTruthy();
});

test('Los ensayos omitidos o tipos pendientes conservan advertencia de integración', async () => {
  const resumen = { calicatas: 2, ensayos: 3, integrados: 2, omitidos: 1,
    tipos_pendientes: ['cbr_anillo'], total_avisos: 1, avisos: ['CBR pendiente'] };
  axios.get.mockResolvedValue({ data: new Blob(['xlsm']), headers: {
    'x-maestro-resumen': Buffer.from(JSON.stringify(resumen)).toString('base64'),
  } });
  render(<MaestroDescarga />);
  fireEvent.click(screen.getByText('Preparar Excel maestro'));
  await screen.findByText('CBR pendiente');
  expect(screen.getByText('Registros omitidos: 1.')).toBeTruthy();
  expect(screen.getByText('Tipos pendientes: cbr_anillo.')).toBeTruthy();
  expect(screen.getByText(/Hay ensayos omitidos o tipos pendientes de integrar/)).toBeTruthy();
});
