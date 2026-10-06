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
