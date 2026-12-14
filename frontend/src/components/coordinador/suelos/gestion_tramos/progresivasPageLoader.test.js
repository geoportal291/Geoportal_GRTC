import { createProgresivasPageLoader } from './progresivasPageLoader';

test('descarta respuestas antiguas aunque el transporte ignore abort', async () => {
  const pending = [];
  const loader = createProgresivasPageLoader((params, signal) => new Promise(resolve => pending.push({ resolve, signal })));
  const first = loader.load('first', {});
  const second = loader.load('second', {});
  expect(pending[0].signal.aborted).toBe(true);
  pending[1].resolve({ rows: [2] });
  expect((await second).data.rows).toEqual([2]);
  pending[0].resolve({ rows: [1] });
  expect(await first).toEqual({ cancelled: true });
});

test('cancelar evita propagar un error de una petición obsoleta', async () => {
  let reject;
  const loader = createProgresivasPageLoader(() => new Promise((resolve, rejectRequest) => { reject = rejectRequest; }));
  const request = loader.load('page', {});
  loader.cancel();
  reject(new Error('fallo antiguo'));
  expect(await request).toEqual({ cancelled: true });
});

test('revisitar usa caché y la invalidación vuelve a consultar', async () => {
  const fetchPage = jest.fn(async () => ({ rows: [1], total: 1 }));
  const loader = createProgresivasPageLoader(fetchPage);
  await loader.load('project1:page1', {});
  expect((await loader.load('project1:page1', {})).cached).toBe(true);
  expect(fetchPage).toHaveBeenCalledTimes(1);
  loader.invalidate();
  await loader.load('project1:page1', {});
  expect(fetchPage).toHaveBeenCalledTimes(2);
});

test('la caché elimina la página menos usada y caduca a los 60 segundos', async () => {
  let now = 1000;
  const time = jest.spyOn(Date, 'now').mockImplementation(() => now);
  const fetchPage = jest.fn(async () => ({}));
  const loader = createProgresivasPageLoader(fetchPage, 2);
  await loader.load('a', {});
  await loader.load('b', {});
  await loader.load('a', {});
  await loader.load('c', {});
  expect((await loader.load('b', {})).cached).toBe(false);
  now += 60001;
  expect((await loader.load('b', {})).cached).toBe(false);
  time.mockRestore();
});
