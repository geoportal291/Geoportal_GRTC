const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const {
    obtenerProyectosPermitidos,
    puedeVerEnsayo,
    crearMiddlewareLecturaEnsayo,
    filtrarEnsayosPermitidos
} = require('./ensayosAccesoService');

const usuario = { id: 7, rol_nombre: 'ESPECIALISTA' };
const resFake = () => ({
    statusCode: 200,
    jsonData: undefined,
    status(statusCode) { this.statusCode = statusCode; return this; },
    json(jsonData) { this.jsonData = jsonData; return this; }
});

test('ACL: usa los proyectos asignados, por cualquier forma de asignación existente', async () => {
    const ids = await obtenerProyectosPermitidos(usuario, async (id) => {
        assert.equal(id, 7);
        return [{ proyecto_id: 11 }, { proyecto_id: '12' }];
    });
    assert.deepEqual([...ids], ['11', '12']);
    assert.equal(puedeVerEnsayo({ proyecto_id: '11' }, ids), true);
    assert.equal(puedeVerEnsayo({ proyecto_id: 12 }, ids), true);
    assert.equal(puedeVerEnsayo({ proyecto_id: 99 }, ids), false);
    assert.equal(puedeVerEnsayo({ proyecto_id: null }, ids), false);
});

test('ACL: ADMIN puede ver ensayos existentes sin buscar asignaciones', async () => {
    const ids = await obtenerProyectosPermitidos({ id: 1, rol_nombre: 'ADMIN' }, () => {
        throw Error('No debe buscar asignaciones para ADMIN');
    });
    assert.equal(ids, null);
    assert.equal(puedeVerEnsayo({ proyecto_id: null }, ids), true);
    assert.equal(puedeVerEnsayo(null, ids), false);
});

test('Middleware: permite progresiva, cantera y fuente de agua del proyecto asignado', async () => {
    for (const tipo of ['progresiva', 'cantera', 'fuente_agua']) {
        const ensayo = { id: 50, parent_type: tipo, proyecto_id: '11' };
        const middleware = crearMiddlewareLecturaEnsayo({
            buscarProyectosAsignados: async () => [{ proyecto_id: 11 }],
            obtenerDetalleEnsayo: async (id, opciones) => {
                assert.equal(id, '50');
                assert.deepEqual(opciones, { skipBackfill: true });
                return ensayo;
            }
        });
        const req = { user: usuario, params: { id: '50' } };
        const res = resFake();
        let siguiente = false;
        await middleware(req, res, () => { siguiente = true; });
        assert.equal(siguiente, true, tipo);
        assert.equal(req.ensayoAutorizado, ensayo);
        assert.equal(res.jsonData, undefined);
    }
});

test('Middleware: rechaza otros proyectos, ensayos sin proyecto y ensayos inexistentes', async () => {
    for (const [ensayo, codigo] of [
        [{ id: 50, proyecto_id: 99 }, 403],
        [{ id: 50, proyecto_id: null }, 403],
        [null, 404]
    ]) {
        const middleware = crearMiddlewareLecturaEnsayo({
            buscarProyectosAsignados: async () => [{ proyecto_id: 11 }],
            obtenerDetalleEnsayo: async () => ensayo
        });
        const req = { user: usuario, params: { id: '50' } };
        const res = resFake();
        await middleware(req, res, () => { throw Error('No debe continuar'); });
        assert.equal(res.statusCode, codigo);
        assert.equal(req.ensayoAutorizado, undefined);
    }
});

test('Lista: verifica pertenencia real aunque proyecto_id de ensayos sea obsoleto', async () => {
    const proyectos = new Set(['11']);
    const lista = [{ id: 1, proyecto_id: 11 }, { id: 2, proyecto_id: 11 }, { id: 3, proyecto_id: null }];
    const detalles = {
        1: { proyecto_id: 11 },
        2: { proyecto_id: 99 },
        3: { proyecto_id: 11 }
    };
    const idsConsultados = [];
    const visibles = await filtrarEnsayosPermitidos(lista, proyectos, async (id, opciones) => {
        idsConsultados.push(id);
        assert.deepEqual(opciones, { skipBackfill: true, omitProctorGranulometria: true });
        return detalles[id];
    });
    assert.deepEqual(visibles.map((ensayo) => ensayo.id), [1, 3]);
    assert.deepEqual(idsConsultados, [1, 2, 3]);
    const admin = await filtrarEnsayosPermitidos(lista, null, () => {
        throw Error('ADMIN no necesita resolver cada ensayo');
    });
    assert.equal(admin, lista);
});

test('Rutas: autenticación antes de la ACL en cada endpoint protegido', () => {
    const index = fs.readFileSync(path.join(__dirname, '..', 'index.js'), 'utf8');
    assert.match(index, /app\.get\('\/api\/ensayos\/details', authenticateToken,/);
    assert.match(index, /app\.get\('\/api\/ensayos\/details\/:id', authenticateToken, autorizarLecturaEnsayo,/);
    assert.match(index, /app\.get\('\/api\/ensayos\/:id\/reporte-excel', authenticateToken, autorizarLecturaEnsayo,/);
});
