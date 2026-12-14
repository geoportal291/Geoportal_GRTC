import React from 'react';
import { render, screen, act, waitFor, fireEvent } from '@testing-library/react';
import TramoDashboardMap from './TramoDashboardMap';
import axiosInstance from '../../../../api/axios';

jest.mock('../../../../api/axios', () => ({ get: jest.fn() }));
jest.mock('../mapa/SuelosMap', () => function MockMap(props) {
  return <div data-testid="map" data-points={props.progresivasData.map(point => point.id).join(',')} data-trazado={props.trazadoIds.join(',')} />;
});
const deferred = () => { let resolve; const promise = new Promise(done => { resolve = done; }); return { promise, resolve }; };
beforeEach(() => axiosInstance.get.mockReset());

test('descarta respuestas de otro tramo y comparte el conteo del tramo actual', async () => {
  const first = deferred(); const second = deferred();
  axiosInstance.get.mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
  const count = jest.fn();
  const view = render(<TramoDashboardMap tramo={{ id: 1, kml_trazado_id: 10 }} projectId={8} onProgresivasCount={count} />);
  const firstSignal = axiosInstance.get.mock.calls[0][1].signal;
  view.rerender(<TramoDashboardMap tramo={{ id: 2, kml_trazado_id: 20 }} projectId={8} onProgresivasCount={count} />);
  expect(firstSignal.aborted).toBe(true);
  await act(async () => second.resolve({ data: { children: [{ id: 201 }, { id: 202 }] } }));
  expect(screen.getByTestId('map').getAttribute('data-points')).toBe('201,202');
  expect(screen.getByTestId('map').getAttribute('data-trazado')).toBe('20');
  await act(async () => first.resolve({ data: [{ id: 101 }] }));
  expect(screen.getByTestId('map').getAttribute('data-points')).toBe('201,202');
  expect(count).toHaveBeenLastCalledWith(2);
});

test('permite reintentar una carga fallida y limpia la solicitud al desmontar', async () => {
  const pending = deferred();
  axiosInstance.get.mockRejectedValueOnce(new Error('sin conexión')).mockReturnValueOnce(pending.promise);
  const view = render(<TramoDashboardMap tramo={{ id: 1 }} projectId={8} />);
  await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy());
  fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }));
  expect(axiosInstance.get).toHaveBeenCalledTimes(2);
  view.unmount();
  expect(axiosInstance.get.mock.calls[1][1].signal.aborted).toBe(true);
});
