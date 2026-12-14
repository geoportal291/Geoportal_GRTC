import { act, renderHook } from '@testing-library/react';
import axios from 'axios';
import useProgresivasPages from './useProgresivasPages';

jest.mock('axios', () => ({ __esModule: true, default: { get: jest.fn() } }));
const getAuthHeaders = () => ({ Authorization: 'Bearer fixture' });
const base = { apiUrl: '', projectId: 1, tramoId: 10, page: 1, search: '', limit: 20, getAuthHeaders };
beforeEach(() => { jest.useFakeTimers(); axios.get.mockReset(); });
afterEach(() => { jest.useRealTimers(); });
const flush = async () => { await act(async () => { jest.advanceTimersByTime(0); await Promise.resolve(); }); };

test('conserva filas al paginar, aísla tramo y no acepta respuesta antigua', async () => {
  const pending = [];
  axios.get.mockImplementation(() => new Promise(resolve => pending.push(resolve)));
  const { result, rerender } = renderHook(props => useProgresivasPages(props), { initialProps: base });
  await flush();
  await act(async () => pending[0]({ data: { data: [{ id: 1 }], total: 40 } }));
  rerender({ ...base, page: 2 });
  expect(result.current.loading).toBe(true);
  expect(result.current.rows).toEqual([{ id: 1 }]);
  await flush();
  rerender({ ...base, tramoId: 20 });
  expect(result.current.rows).toEqual([]);
  await flush();
  await act(async () => pending[1]({ data: { data: [{ id: 2 }], total: 40 } }));
  expect(result.current.loading).toBe(true);
  expect(result.current.rows).toEqual([]);
  await act(async () => pending[2]({ data: { data: [{ id: 20 }], total: 1 } }));
  expect(result.current.rows).toEqual([{ id: 20 }]);
});

test('búsqueda espera 250ms y cancela teclas intermedias', async () => {
  axios.get.mockResolvedValue({ data: { data: [], total: 0 } });
  const { rerender } = renderHook(props => useProgresivasPages(props), { initialProps: base });
  await flush();
  rerender({ ...base, search: '0' });
  await act(async () => { jest.advanceTimersByTime(100); });
  rerender({ ...base, search: '0+100' });
  await act(async () => { jest.advanceTimersByTime(249); });
  expect(axios.get).toHaveBeenCalledTimes(1);
  await act(async () => { jest.advanceTimersByTime(1); });
  expect(axios.get).toHaveBeenCalledTimes(2);
  expect(axios.get.mock.calls[1][1].params.search).toBe('0+100');
});

test('error permite reintentar y cambiar proyecto no reutiliza su caché', async () => {
  axios.get.mockRejectedValueOnce(new Error('sin conexión')).mockResolvedValue({ data: { data: [{ id: 1 }], total: 1 } });
  const { result, rerender } = renderHook(props => useProgresivasPages(props), { initialProps: base });
  await flush();
  expect(result.current.loading).toBe(false);
  expect(result.current.error).toBe('sin conexión');
  act(() => result.current.invalidate());
  await flush();
  expect(result.current.error).toBeNull();
  expect(result.current.rows).toEqual([{ id: 1 }]);
  rerender({ ...base, projectId: 2 });
  expect(result.current.rows).toEqual([]);
  await flush();
  expect(axios.get).toHaveBeenCalledTimes(3);
});
