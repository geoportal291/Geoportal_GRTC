const test = require('node:test');
const assert = require('node:assert/strict');

const connectionPath = require.resolve('../conexion');
require.cache[connectionPath] = {
    id: connectionPath,
    filename: connectionPath,
    loaded: true,
    exports: { query() { throw new Error('La prueba no debe acceder a PostgreSQL'); } }
};

const { __testables } = require('./ensayosService');

const tipoConfig = {
    config_tabla: {
        tables: [{
            key: 'datos_entrada',
            fields: [
                { key: 'fecha', type: 'date' },
                { key: 'codigo_molde', type: 'text' },
                { key: 'volumen_molde', type: 'number' },
                { key: 'peso_martillo', type: 'number' },
                { key: 'densidad_calculada', type: 'calculated' }
            ],
            rows: [{ key: 'm1' }],
            headers: [
                { key: 'peso_molde', type: 'input' },
                { key: 'densidad_humeda', type: 'calculated' }
            ]
        }]
    }
};

test('Importación admite fields editables de tablas y sigue descartando calculados', () => {
    const payload = __testables.buildImportPayloadFromRow([
        '2025-11-19', 'M-01', '2145', '4.54', '99', '5672', '2.07'
    ], [
        { key: 'tables.datos_entrada.fecha', header: 'Fecha' },
        { key: 'tables.datos_entrada.codigo_molde', header: 'Código Molde' },
        { key: 'tables.datos_entrada.volumen_molde', header: 'Volumen Molde' },
        { key: 'tables.datos_entrada.peso_martillo', header: 'Peso Martillo' },
        { key: 'tables.datos_entrada.densidad_calculada', header: 'Densidad calculada' },
        { key: 'tables.datos_entrada.m1.peso_molde', header: 'Peso Molde' },
        { key: 'tables.datos_entrada.m1.densidad_humeda', header: 'Densidad Húmeda' }
    ], tipoConfig);

    assert.deepEqual(payload.datos_formulario, {
        tables: {
            datos_entrada: {
                fecha: '2025-11-19',
                codigo_molde: 'M-01',
                volumen_molde: 2145,
                peso_martillo: 4.54,
                m1: { peso_molde: 5672 }
            }
        }
    });
});

test('Fields de tablas respetan el filtro de campos editables', () => {
    const paths = __testables.buildImportablePathsSet(tipoConfig);
    assert.equal(paths.has('tables.datos_entrada.fecha'), true);
    assert.equal(paths.has('tables.datos_entrada.codigo_molde'), true);
    assert.equal(paths.has('tables.datos_entrada.volumen_molde'), true);
    assert.equal(paths.has('tables.datos_entrada.peso_martillo'), true);
    assert.equal(paths.has('tables.datos_entrada.densidad_calculada'), false);
    assert.equal(paths.has('tables.datos_entrada.m1.peso_molde'), true);
    assert.equal(paths.has('tables.datos_entrada.m1.densidad_humeda'), false);
});

test('Mediciones numéricas y fechas nativas Excel conservan precisión y fecha ISO', () => {
    const XLSX = require('xlsx');
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, XLSX.utils.aoa_to_sheet([
        [new Date('2025-11-19T00:00:00Z'), 11342.73314614411]
    ], { cellDates: true }), 'Datos');
    const roundTrip = XLSX.read(XLSX.write(wb, { type: 'buffer', bookType: 'xlsx' }), { type: 'buffer', cellDates: true });
    const rows = XLSX.utils.sheet_to_json(roundTrip.Sheets.Datos, { header: 1, raw: true });
    const payload = __testables.buildImportPayloadFromRow(rows[0], [
        { key: 'tables.datos_entrada.fecha', header: 'Fecha' },
        { key: 'tables.datos_entrada.m1.peso_molde', header: 'Peso Molde' }
    ], tipoConfig);
    assert.equal(payload.datos_formulario.tables.datos_entrada.fecha, '2025-11-19');
    assert.equal(payload.datos_formulario.tables.datos_entrada.m1.peso_molde, 11342.73314614411);
});
