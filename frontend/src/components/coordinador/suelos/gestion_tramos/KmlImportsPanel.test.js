import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import axios from 'axios';
import KmlImportsPanel from './KmlImportsPanel';

jest.mock('axios', () => ({ __esModule: true, default: { get: jest.fn(), post: jest.fn() } }));
const getAuthHeaders = () => ({ Authorization: 'Bearer fixture' });
beforeEach(() => { axios.get.mockReset(); axios.post.mockReset(); });

test('el retiro requiere revisar candidatos y confirmación explícita', async () => {
  axios.get.mockResolvedValue({ data: { canManage: true, imports: [{ id: 7, filename: 'puntos.kmz', totalPoints: 5 }] } });
  axios.post.mockResolvedValueOnce({ data: { token: 'fixture-preview', filename: 'puntos.kmz', candidateCount: 3, protectedCount: 2, protected: [{ id: 9, codigo: '0100', reasons: ['Tiene ensayos'] }] } });
  render(<KmlImportsPanel apiUrl="" tramoId={10} getAuthHeaders={getAuthHeaders} />);
  fireEvent.click(screen.getByText('Archivos KML / KMZ importados'));
  fireEvent.click(await screen.findByRole('button', { name: 'Revisar retiro' }));
  const retire = await screen.findByRole('button', { name: 'Retirar 3 progresivas sin datos' });
  expect(retire.disabled).toBe(true);
  expect(screen.getByText('registros protegidos que se conservarán')).toBeTruthy();
  expect(axios.post).toHaveBeenCalledTimes(1);
  fireEvent.click(screen.getByRole('checkbox'));
  expect(retire.disabled).toBe(false);
  axios.post.mockResolvedValueOnce({ data: { retiredCount: 3, protectedCount: 2, backupId: 4 } });
  fireEvent.click(retire);
  await waitFor(() => expect(axios.post).toHaveBeenCalledTimes(2));
  expect(axios.post.mock.calls[1][1]).toEqual({ token: 'fixture-preview', confirmed: true, expectedCount: 3 });
});

test('la preparación pendiente se muestra sin ofrecer un retiro', async () => {
  axios.get.mockRejectedValue({ response: { data: { error: 'Preparación de importaciones pendiente' } } });
  render(<KmlImportsPanel apiUrl="" tramoId={10} getAuthHeaders={getAuthHeaders} />);
  fireEvent.click(screen.getByText('Archivos KML / KMZ importados'));
  expect(await screen.findByRole('alert')).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Revisar retiro' })).toBeNull();
  expect(axios.post).not.toHaveBeenCalled();
});

test('ningún registro protegido habilita retiro si no hay candidatos', async () => {
  axios.get.mockResolvedValue({ data: { canManage: true, imports: [{ id: 'legacy', filename: 'puntos.kml' }] } });
  axios.post.mockResolvedValueOnce({ data: { token: 'fixture', candidateCount: 0, protectedCount: 5 } });
  render(<KmlImportsPanel apiUrl="" tramoId={10} getAuthHeaders={getAuthHeaders} />);
  fireEvent.click(screen.getByText('Archivos KML / KMZ importados'));
  fireEvent.click(await screen.findByRole('button', { name: 'Revisar retiro' }));
  const retire = await screen.findByRole('button', { name: 'Retirar 0 progresivas sin datos' });
  fireEvent.click(screen.getByRole('checkbox'));
  expect(retire.disabled).toBe(true);
  fireEvent.click(retire);
  expect(axios.post).toHaveBeenCalledTimes(1);
});
