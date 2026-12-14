const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

// Aislar el handler real evita conexiones y servicios externos en estas pruebas.
const source = fs.readFileSync(require.resolve('./progresivasService'), 'utf8');
const handlerSource = source.slice(source.indexOf('const getSubProgresivas ='), source.indexOf('// --- NON-PAGINATED FUNCTION'));
const makeHandler = query => vm.runInNewContext(`${handlerSource}\ngetSubProgresivas`, { db: { query }, console });
const response = () => ({ body: null, json(body) { this.body = JSON.parse(JSON.stringify(body)); return this; }, status(code) { this.code = code; return this; } });

for (const search of ['', '0+100']) {
    test(`conteo y página concurren; página vacía omite estratos (búsqueda ${search || 'vacía'})`, async () => {
        const calls = [];
        const resolvers = [];
        const handler = makeHandler((sql, params) => {
            calls.push({ sql, params: Array.from(params) });
            return new Promise(resolve => resolvers.push(resolve));
        });
        const res = response();
        const running = handler({ params: { id: '7' }, query: { page: '2', limit: '20', search } }, res);
        assert.equal(calls.length, 2, 'Ambas consultas empiezan antes de resolver la primera');
        assert.equal(calls[1].params.at(-1), 20);
        if (search) assert.deepEqual(calls[0].params, [7, '%0100%', '%0+100%']);
        resolvers[1]({ rows: [] });
        resolvers[0]({ rows: [{ count: '20' }] });
        await running;
        assert.equal(calls.length, 2);
        assert.deepEqual(res.body, { total: 20, data: [] });
    });
}

test('conserva estratos, ensayos completos y progresivas sin estratos', async () => {
    const calls = [];
    const rows = [
        [{ count: '2' }],
        [{ id: 1, codigo: '0+100' }, { id: 2, codigo: '0+200' }],
        [{ id: 10, progresiva_id: 1, orden: 1 }],
        [{ id: 30, estrato_id: 10, datos_formulario: { humedad: 12 }, config_calculos: { formula: 'x' } }]
    ];
    const handler = makeHandler(async (sql, params) => {
        calls.push(Array.from(params));
        return { rows: rows[calls.length - 1] };
    });
    const res = response();
    await handler({ params: { id: '7' }, query: {} }, res);
    assert.equal(calls.length, 4);
    assert.deepEqual(Array.from(calls[2][0]), [1, 2]);
    assert.deepEqual(Array.from(calls[3][0]), [10]);
    assert.equal(res.body.total, 2);
    assert.deepEqual(res.body.data[0].estratos_perfil[0].ensayos, rows[3]);
    assert.deepEqual(res.body.data[1].estratos_perfil, []);
});

test('error de una consulta mantiene respuesta de error del endpoint', async () => {
    const handler = makeHandler(async () => { throw new Error('simulado'); });
    const res = response();
    await handler({ params: { id: '7' }, query: {} }, res);
    assert.equal(res.code, 500);
    assert.deepEqual(res.body, { error: 'Error al obtener sub-progresivas.' });
});
