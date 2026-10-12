const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { EventEmitter } = require('events');

function cargar(stdout, limits = null) {
  let cleaned = 0, spawned = 0;
  const stream = new EventEmitter();
  stream.write = () => true;
  stream.end = () => queueMicrotask(() => stream.emit('finish'));
  stream.destroy = () => {};
  const mocks = {
    fs: { createWriteStream: () => stream, promises: {
      mkdtemp: async () => path.join(require('os').tmpdir(), 'grtc-test-maestro'),
      stat: async () => ({ size: 100 }), rm: async () => { cleaned++; },
    } },
    '../conexion': { query: async (sql, params) => {
      if (!limits) return { rows: sql.includes('json_agg') ? [{ id: 1, estratos: [], tramo_id: 2 }] : [] };
      const total = sql.includes('json_agg') ? limits.calicatas : limits.ensayos;
      const cursor = params[2];
      return { rows: Array.from({ length: Math.max(0, Math.min(25, total - cursor)) }, (_, i) => ({ id: cursor + i + 1, estratos: [], tramo_id: 2 })) };
    } },
    './proyectosService': { getProyectoById: async () => ({ id: 1 }), getAssignedDetailedProyectos: async () => [] },
    './progresivasService': { getProgresivaById: async () => ({ id: 2, proyecto_id: 1 }) },
    child_process: { spawn: (exe, args) => {
      const plantillaPos = args.indexOf('--plantilla');
      assert.ok(plantillaPos >= 0, 'El servicio debe pasar la plantilla explícita al worker');
      assert.equal(args[plantillaPos + 1], path.join(__dirname, '..', 'templates', 'maestro_integrado.xlsm'));
      assert.ok(path.isAbsolute(args[plantillaPos + 1]));
      spawned++;
      const proc = new EventEmitter(); proc.stdout = new EventEmitter(); proc.stderr = new EventEmitter(); proc.kill = () => {};
      queueMicrotask(() => { proc.stdout.emit('data', Buffer.from(stdout)); proc.emit('close', 0); });
      return proc;
    } },
  };
  const sandbox = { module: { exports: {} }, Buffer, process, setTimeout, clearTimeout,
    require: (name) => mocks[name] || require(name) };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, 'maestroSuelosService.js'), 'utf8'), {
    ...sandbox, __dirname,
  });
  return { service: sandbox.module.exports, counts: () => ({ cleaned, spawned }) };
}

test('Conserva resumen stdout y mantiene bloqueo hasta descarga/limpieza', async () => {
  const { service, counts } = cargar(JSON.stringify({ ok: true, calicatas: 1, ensayos: 0, avisos: ['Aviso de prueba'] }));
  const archivo = await service.generarMaestro(1, null, { rol_nombre: 'ADMIN' });
  assert.equal(archivo.reporte.avisos[0], 'Aviso de prueba');
  await assert.rejects(service.generarMaestro(1, null, { rol_nombre: 'ADMIN' }), (err) => err.status === 429);
  await archivo.limpiar(); await archivo.limpiar();
  assert.equal(counts().cleaned, 1);
});

test('Rechaza stdout sin resumen verificable y limpia archivo temporal', async () => {
  const { service, counts } = cargar('no json');
  await assert.rejects(service.generarMaestro(1, null, { rol_nombre: 'ADMIN' }), (err) => err.status === 502);
  assert.equal(counts().cleaned, 1);
});

test('Proyecto no autorizado no consulta datos ni genera proceso', async () => {
  const { service, counts } = cargar('{}');
  await assert.rejects(service.generarMaestro(1, null, { id: 4, rol_nombre: 'USUARIO' }), (err) => err.status === 403);
  assert.equal(counts().spawned, 0);
});

test('Capacidad separada permite 1000 calicatas y 1000 ensayos con páginas de 25', async () => {
  const { service, counts } = cargar(JSON.stringify({ ok: true, avisos: [] }), { calicatas: 1000, ensayos: 1000 });
  const archivo = await service.generarMaestro(1, null, { rol_nombre: 'ADMIN' });
  assert.equal(counts().spawned, 1);
  await archivo.limpiar();
});

test('1001 calicatas o ensayos rechaza antes del worker y libera bloqueo', async () => {
  for (const limits of [{ calicatas: 1001, ensayos: 0 }, { calicatas: 1, ensayos: 1001 }]) {
    const { service, counts } = cargar('{}', limits);
    await assert.rejects(service.generarMaestro(1, null, { rol_nombre: 'ADMIN' }), (err) => err.status === 413);
    assert.equal(counts().spawned, 0);
    assert.equal(counts().cleaned, 1);
  }
});

test('Normaliza únicamente código vial explícito y no fabrica desde identificador', () => {
  const { service } = cargar('{}');
  for (const codigo of [104, '104']) assert.equal(service.normalizarCodigoTramo(codigo), 'CU104');
  assert.equal(service.normalizarCodigoTramo(100), 'CU100');
  assert.equal(service.normalizarCodigoTramo('7'), 'CU007');
  assert.equal(service.normalizarCodigoTramo('CU-104'), 'CU-104');
  for (const codigo of [null, undefined, '', '9999', 'desconocido']) assert.equal(service.normalizarCodigoTramo(codigo), codigo);
  const tramo = { id: 104 };
  assert.equal(service.normalizarCodigoTramo(tramo.codigo), undefined);
  assert.deepEqual(tramo, { id: 104 });
});
