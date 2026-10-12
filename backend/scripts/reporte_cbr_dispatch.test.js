const { test } = require('node:test');
const assert = require('node:assert/strict');
const Module = require('module');
const { requiereInformeCbrVariante, generarInformeExcel } = require('../services/reporteExcelService');

test('selección CBR conserva estándar y rechaza variantes incluso desconocidas', () => {
    for (const variant of ['', 'Estándar', 'estandar', 'standard']) {
        assert.equal(requiereInformeCbrVariante({ config_key: 'cbr', datos_formulario: { general_fields: { variante_cbr: variant } } }), false);
    }
    for (const variant of ['Anillo', 'Inalterada', 'Inalterado', 'A25', 'histórica desconocida']) {
        assert.equal(requiereInformeCbrVariante({ config_key: 'cbr', datos_formulario: { 'general_fields.variante_cbr': variant } }), true);
    }
    assert.equal(requiereInformeCbrVariante({ config_key: 'proctor', datos_formulario: { 'general_fields.variante_cbr': 'A25' } }), false);
});

test('endpoint devuelve 422 antes de lanzar Python para variante', async () => {
    const original = Module._load;
    Module._load = function (name, parent, ...args) {
        if (name === './ensayosService' && parent?.filename.endsWith('reporteExcelService.js')) {
            return { getEnsayoDetailsById: async () => ({ config_key: 'cbr', datos_formulario: { 'general_fields.variante_cbr': 'A25' } }) };
        }
        return original.call(this, name, parent, ...args);
    };
    const res = { status(code) { this.code = code; return this; }, json(payload) { this.payload = payload; return this; } };
    try {
        await generarInformeExcel({ params: { id: 1 }, query: {} }, res);
        assert.equal(res.code, 422);
        assert.equal(res.payload.code, 'CBR_VARIANTE_INFORME_PENDIENTE');
    } finally { Module._load = original; }
});
