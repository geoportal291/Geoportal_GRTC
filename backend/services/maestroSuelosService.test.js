const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { EventEmitter } = require('events');

function cargar(stdout) {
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
    '../conexion': { query: async (sql) => ({ rows: sql.includes('json_agg')
      ? [{ id: 1, estratos: [], tramo_id: 2 }] : [] }) },
    './proyectosService': { getProyectoById: async () => ({ id: 1 }), getAssignedDetailedProyectos: async () => [] },
    './progresivasService': { getProgresivaById: async () => ({ id: 2, proyecto_id: 1 }) },
    child_process: { spawn: () => {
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
