const fs = require('fs');
const os = require('os');
const path = require('path');
const { once } = require('events');
const { spawn } = require('child_process');
const db = require('../conexion');
const proyectos = require('./proyectosService');
const progresivas = require('./progresivasService');

let ocupado = false;
const fallo = (status, message) => Object.assign(new Error(message), { status });
// La UI guarda el segmento numérico del código vial; no derivarlo del ID.
function normalizarCodigoTramo(codigo) {
  const texto = codigo == null ? '' : String(codigo).trim();
  return /^\d{1,3}$/.test(texto) ? `CU${texto.padStart(3, '0')}` : codigo;
}
const CALICATAS_SQL = `SELECT p.id, p.codigo, p.nombre, p.descripcion, p.lado, p.coordenada_este,
 p.coordenada_norte, p.fecha_ejecucion, t.id AS tramo_id, t.nombre AS tramo_nombre, t.codigo AS tramo_codigo,
 COALESCE((SELECT json_agg(e ORDER BY e.orden, e.id) FROM estratos e
 WHERE e.parent_type='progresiva' AND e.parent_id=p.id), '[]'::json) AS estratos
 FROM progresivas p JOIN progresivas t ON t.id=p.parent_id
 WHERE t.proyecto_id=$1 AND ($2::integer IS NULL OR t.id=$2) AND p.id>$3
 ORDER BY p.id LIMIT 25`;
const ENSAYOS_SQL = `SELECT ens.id, ens.identificador, ens.tipo_ensayo, ens.datos_formulario AS datos_ensayo,
 ens.resultado, ens.codigo_ensayo, ens.nombre_ensayo, ens.fecha, ens.estado, te.config_key,
 row_to_json(est) AS estrato,
 json_build_object('id',COALESCE(p.id,can.id,fa.id),'codigo',COALESCE(p.codigo,can.nombre,fa.nombre),'nombre',COALESCE(p.nombre,can.nombre,fa.nombre),'parent_type',est.parent_type,'descripcion',p.descripcion,
 'lado',p.lado,'coordenada_este',p.coordenada_este,'coordenada_norte',p.coordenada_norte,
 'fecha_ejecucion',p.fecha_ejecucion) AS calicata,
 json_build_object('id',COALESCE(t.id,can.tramo_id,fa.tramo_id),'codigo',t.codigo,'nombre',t.nombre) AS tramo
 FROM ensayos ens JOIN estratos est ON est.id=ens.estrato_id
 LEFT JOIN progresivas p ON est.parent_type='progresiva' AND est.parent_id=p.id
 LEFT JOIN progresivas t ON t.id=p.parent_id
 LEFT JOIN canteras can ON est.parent_type='cantera' AND est.parent_id=can.id
 LEFT JOIN fuentes_agua_suelos fa ON est.parent_type='fuente_agua' AND est.parent_id=fa.id
 LEFT JOIN tipo_ensayo te ON te.id=ens.tipo_ensayo
 WHERE COALESCE(t.proyecto_id,p.proyecto_id,can.id_proyecto,fa.id_proyecto)=$1
 AND ($2::integer IS NULL OR COALESCE(t.id,can.tramo_id,fa.tramo_id)=$2) AND ens.id>$3
 ORDER BY ens.id LIMIT 25`;

async function generarMaestro(proyectoId, tramoId, usuario, signal) {
  const validId = (value) => /^\d+$/.test(String(value)) && Number.isSafeInteger(Number(value)) && Number(value) > 0;
  if (!validId(proyectoId) || (tramoId != null && !validId(tramoId))) throw fallo(400, 'Proyecto o tramo inválido');
  let proyecto;
  if (usuario.rol_nombre === 'ADMIN') proyecto = await proyectos.getProyectoById(proyectoId);
  else proyecto = (await proyectos.getAssignedDetailedProyectos(usuario.id)).find((p) => String(p.id) === String(proyectoId));
  if (!proyecto) throw fallo(403, 'No tiene acceso al proyecto solicitado');
  const tramo = tramoId == null ? null : await progresivas.getProgresivaById(tramoId);
  if (tramoId != null && (!tramo || tramo.parent_id || String(tramo.proyecto_id) !== String(proyectoId))) throw fallo(400, 'El tramo no pertenece al proyecto');
  if (ocupado) throw fallo(429, 'Ya se está generando un maestro. Intente nuevamente al finalizar');
  ocupado = true;
  let dir, stream, entregado = false, worker;
  const abort = () => worker?.kill();
  signal?.addEventListener('abort', abort, { once: true });
  const checkAbort = () => { if (signal?.aborted) throw fallo(499, 'Descarga cancelada'); };
  try {
    checkAbort();
    dir = await fs.promises.mkdtemp(path.join(os.tmpdir(), 'grtc-maestro-'));
    const payload = path.join(dir, 'payload.ndjson');
    const output = path.join(dir, 'Maestro_MTC.xlsm');
    stream = fs.createWriteStream(payload, { flags: 'wx' });
    let streamError;
    stream.on('error', (err) => { streamError = err; });
    let bytes = 0;
    const write = async (record) => {
      checkAbort();
      if (streamError) throw streamError;
      const line = JSON.stringify(record) + '\n';
      bytes += Buffer.byteLength(line);
      if (bytes > 30 * 1024 * 1024) throw fallo(413, 'Los datos exceden 30 MB; seleccione un tramo menor');
      if (!stream.write(line)) await once(stream, 'drain');
    };
    await write({ kind: 'meta', proyecto, tramo: tramo ? { ...tramo, codigo: normalizarCodigoTramo(tramo.codigo) } : null });
    let count = 0;
    for (const [kind, sql] of [['calicata', CALICATAS_SQL], ['ensayo', ENSAYOS_SQL]]) {
      let countKind = 0;
      let cursor = 0;
      while (true) {
        checkAbort();
        const { rows } = await db.query(sql, [Number(proyectoId), tramoId == null ? null : Number(tramoId), cursor]);
        for (const row of rows) {
          if (++countKind > 1000) throw fallo(413, `El alcance excede 1000 registros de ${kind}; seleccione un tramo menor`);
          count++;
          if (kind === 'calicata') {
            if (row.estratos.length > 50) throw fallo(413, 'Una calicata excede 50 estratos');
            await write({ kind, calicata: { ...row, estratos: undefined }, estratos: row.estratos,
              tramo: { id: row.tramo_id, codigo: normalizarCodigoTramo(row.tramo_codigo), nombre: row.tramo_nombre } });
          } else await write({ kind, ...row, tramo: row.tramo ? { ...row.tramo, codigo: normalizarCodigoTramo(row.tramo.codigo) } : row.tramo });
          cursor = row.id;
        }
        if (rows.length < 25) break;
      }
    }
    if (!count) throw fallo(400, 'No hay calicatas en el alcance seleccionado');
    const finished = once(stream, 'finish');
    stream.end();
    await finished;
    checkAbort();
    let reporte;
    await new Promise((resolve, reject) => {
      worker = spawn(process.env.PYTHON_EXE || process.env.PYTHON_BIN || (process.platform === 'win32' ? 'python' : 'python3'),
        [path.join(__dirname, '..', 'python_worker', 'excel_maestro.py'), '--payload', payload, '--output', output,
          '--plantilla', path.join(__dirname, '..', 'templates', 'maestro_integrado.xlsm')], { windowsHide: true });
      let errorText = '', outputText = '', expired = false;
      const timer = setTimeout(() => { expired = true; worker.kill(); }, 180000);
      worker.stdout.on('data', (chunk) => { outputText = (outputText + chunk.toString()).slice(-65536); });
      worker.stderr.on('data', (chunk) => { errorText = (errorText + chunk.toString()).slice(-3000); });
      worker.on('error', (err) => { clearTimeout(timer); reject(err); });
      worker.on('close', (code) => {
        clearTimeout(timer);
        if (signal?.aborted) return reject(fallo(499, 'Descarga cancelada'));
        if (expired) return reject(fallo(504, 'La generación excedió tres minutos'));
        if (code !== 0) return reject(Object.assign(fallo(422, 'No se pudo generar el maestro con los datos seleccionados'), { detail: errorText }));
        try {
          reporte = JSON.parse(outputText.trim().split(/\r?\n/).pop());
          if (reporte.ok !== true || !Array.isArray(reporte.avisos)) throw new Error('Resumen inválido');
        } catch (err) { return reject(fallo(502, 'El generador no devolvió un resumen verificable')); }
        resolve();
      });
      if (signal?.aborted) worker.kill();
    });
    const stat = await fs.promises.stat(output);
    if (!stat.size || stat.size > 100 * 1024 * 1024) throw fallo(413, 'El archivo generado supera el tamaño permitido');
    entregado = true;
    let cleaned = false;
    return { ruta: output, reporte, nombre: `Maestro_MTC_Proyecto_${proyectoId}${tramoId == null ? '' : `_Tramo_${tramoId}`}.xlsm`,
      limpiar: async () => {
        if (cleaned) return;
        cleaned = true;
        try { await fs.promises.rm(dir, { recursive: true, force: true }); } finally { ocupado = false; }
      } };
  } catch (err) {
    stream?.destroy();
    if (dir) await fs.promises.rm(dir, { recursive: true, force: true });
    throw err;
  } finally {
    signal?.removeEventListener('abort', abort);
    if (!entregado) ocupado = false;
  }
}

module.exports = { generarMaestro, normalizarCodigoTramo, CALICATAS_SQL, ENSAYOS_SQL };
