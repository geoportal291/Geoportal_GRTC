const db = require('../conexion');
const progresivas = require('./progresivasService');
const proyectos = require('./proyectosService');
const estratosService = require('./estratosService');
const fichaService = require('./fichaCalicataService');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawn } = require('child_process');

let generandoExcel = false;

function imagenLocal(url, uploadsDir) {
    // Las URLs OCI/HTTP permanecen como referencia; este worker no tiene red.
    if (typeof url !== 'string' || !url.startsWith('/uploads/')) return null;
    let relative;
    try { relative = decodeURIComponent(url.slice('/uploads/'.length)); } catch { return null; }
    const candidate = path.resolve(uploadsDir, relative);
    const rel = path.relative(uploadsDir, candidate);
    if (!rel || rel.startsWith('..') || path.isAbsolute(rel)) return null;
    return candidate;
}

async function generarExcel(progresivaId, usuario) {
    if (generandoExcel) throw fallo(429, 'Se está generando otro Excel. Intente nuevamente en unos segundos');
    generandoExcel = true;
    let dir;
    let entregado = false;
    try {
        const entregable = await getEntregable(progresivaId, usuario);
        dir = await fs.promises.mkdtemp(path.join(os.tmpdir(), 'grtc-calicata-'));
        const uploadsDir = path.resolve(__dirname, '..', 'uploads');
        const payload = {
            meta: entregable.progresiva,
            estratos: entregable.estratos.map((e) => e.ficha),
            fotos: entregable.fotos.map((f) => ({ ...f, ruta_local: imagenLocal(f.url, uploadsDir) })),
            ensayos: entregable.estratos.flatMap((e) => e.ensayos.map((ens) => ({
                id: ens.id, codigo: ens.codigo_ensayo, tipo: ens.tipo_ensayo_descripcion || ens.config_key,
                estrato: e.nombre, estado: ens.estado,
            }))),
        };
        const input = path.join(dir, 'payload.json');
        const salida = path.join(dir, 'calicata.xlsx');
        await fs.promises.writeFile(input, JSON.stringify(payload), 'utf8');
        await new Promise((resolve, reject) => {
            const script = path.join(__dirname, '..', 'python_worker', 'calicata_completa_excel.py');
            const proc = spawn(process.env.PYTHON_EXE || process.env.PYTHON_BIN || (process.platform === 'win32' ? 'python' : 'python3'),
                [script, '--payload', input, '--salida', salida, '--imagenes-dir', uploadsDir],
                { windowsHide: true });
            let stderr = '';
            let expired = false;
            const timer = setTimeout(() => { expired = true; proc.kill(); }, 120000);
            proc.stderr.on('data', (chunk) => { stderr = (stderr + chunk.toString()).slice(-4000); });
            proc.stdout.resume();
            proc.on('error', (err) => { clearTimeout(timer); reject(err); });
            proc.on('close', (code) => {
                clearTimeout(timer);
                if (expired) return reject(fallo(504, 'La generación del Excel excedió el tiempo permitido'));
                if (code !== 0) return reject(Object.assign(fallo(500, 'No se pudo generar el Excel de calicata'), { detail: stderr }));
                resolve();
            });
        });
        entregado = true;
        let cleaned = false;
        return { ruta: salida, nombre: `Calicata_${String(entregable.progresiva.codigo || progresivaId).replace(/[^a-zA-Z0-9_-]/g, '_')}.xlsx`,
            limpiar: async () => {
                if (cleaned) return;
                cleaned = true;
                try { await fs.promises.rm(dir, { recursive: true, force: true }); }
                finally { generandoExcel = false; }
            } };
    } catch (err) {
        if (dir) await fs.promises.rm(dir, { recursive: true, force: true });
        throw err;
    } finally { if (!entregado) generandoExcel = false; }
}

function fallo(status, message) { return Object.assign(new Error(message), { status }); }

async function getEntregable(progresivaId, usuario) {
    if (!/^\d+$/.test(String(progresivaId)) || Number(progresivaId) <= 0) throw fallo(400, 'Identificador de calicata inválido');
    const progresiva = await progresivas.getProgresivaById(progresivaId);
    if (!progresiva) throw fallo(404, 'Calicata no encontrada');
    if (!progresiva.parent_id) throw fallo(400, 'Seleccione una calicata del tramo');
    const padre = progresiva.parent_id
        ? await progresivas.getProgresivaById(progresiva.parent_id) : null;
    const proyectoId = progresiva.proyecto_id || padre?.proyecto_id;
    if (!proyectoId) throw fallo(403, 'La calicata no tiene proyecto verificable');
    let proyecto;
    if (usuario.rol_nombre !== 'ADMIN') {
        const asignados = await proyectos.getAssignedDetailedProyectos(usuario.id);
        if (!asignados.some((p) => String(p.id) === String(proyectoId))) throw fallo(403, 'No tiene acceso al proyecto de esta calicata');
        proyecto = asignados.find((p) => String(p.id) === String(proyectoId));
    } else {
        proyecto = await proyectos.getProyectoById(proyectoId);
    }
    const estratos = await estratosService.getEstratosByParent(progresivaId, 'progresiva');
    if (estratos.length > 50) throw fallo(413, 'La calicata excede 50 estratos; genere entregables por secciones');
    const resultados = await db.query(`
        SELECT ens.id, ens.estrato_id, ens.codigo_ensayo, ens.nombre_ensayo, ens.fecha, ens.estado,
               ens.datos_formulario, ens.resultado, te.descripcion AS tipo_ensayo_descripcion,
               te.config_key, te.config_tabla, te.results_config, te.config_graficos
        FROM ensayos ens
        JOIN estratos est ON est.id = ens.estrato_id
        LEFT JOIN tipo_ensayo te ON te.id = ens.tipo_ensayo
        WHERE est.parent_type = 'progresiva' AND est.parent_id = $1
        ORDER BY est.orden, ens.fecha DESC NULLS LAST, ens.id DESC
        LIMIT 201
    `, [progresivaId]);
    if (resultados.rows.length > 200) throw fallo(413, 'La calicata excede 200 ensayos');
    if (Buffer.byteLength(JSON.stringify(resultados.rows), 'utf8') > 10 * 1024 * 1024) throw fallo(413, 'Los resultados exceden 10 MB; genere entregables por secciones');
    const consolidados = [];
    for (const estrato of estratos) {
        const ensayos = resultados.rows.filter((e) => String(e.estrato_id) === String(estrato.id)).map((e) => ({
            id: e.id, codigo_ensayo: e.codigo_ensayo, nombre_ensayo: e.nombre_ensayo,
            fecha: e.fecha, estado: e.estado, tipo_ensayo_descripcion: e.tipo_ensayo_descripcion,
            config_key: e.config_key, resultado: e.resultado, datos_ensayo: e.datos_formulario,
            config: { tableConfig: e.config_tabla, resultsConfig: e.results_config, graficosConfig: e.config_graficos },
        }));
        consolidados.push({ ...estrato, profundidad_desde: estrato.cota_inicial,
            profundidad_hasta: estrato.cota_final, ficha: await fichaService.getFicha(estrato.id), ensayos });
    }
    const imagenes = await progresivas.getImagenesByProgresivaId(progresivaId);
    return { progresiva: { id: progresiva.id, codigo: progresiva.codigo, nombre: progresiva.nombre,
        calicata: progresiva.nombre || progresiva.codigo,
        tramo_nombre: padre?.nombre || consolidados[0]?.ficha?.meta?.tramo_nombre || null,
        descripcion: progresiva.descripcion, proyecto_id: proyectoId,
        proyecto_nombre: proyecto?.nombre_proyecto || proyecto?.proyecto_nom || null, lado: progresiva.lado,
        coordenada_este: progresiva.coordenada_este, coordenada_norte: progresiva.coordenada_norte },
        estratos: consolidados,
        fotos: imagenes.slice(0, 50).map((f) => ({ url: f.imagen_url, nombre: f.nombre_archivo, descripcion: f.descripcion })),
        advertencias: imagenes.length > 50 ? ['Se muestran las primeras 50 fotografías.'] : [] };
}

module.exports = { getEntregable, generarExcel };
