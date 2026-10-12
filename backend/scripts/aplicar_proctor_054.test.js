const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { aplicar, verificar, verificarCbr, SELECT_CONFIG } = require('./aplicar_proctor_054');

function row(enabled = true) {
    return { id: 3, config_tabla: { procedimiento_proctor_abc: enabled,
        general_fields: enabled ? [{ key: 'retenido_n4' }, { key: 'metodo_especificado' }] : [] },
        config_calculos: {}, results_config: { groups: enabled ? [{ fields: [{ name: 'results.proctor_abc.metodo' }] }] : [] } };
}

test('backup-only no ejecuta UPDATE y entrega hash verificable; hash ajeno revierte antes de mutar', async () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'config-backup-test-'));
    const calls = [], before = row(false);
    const client = { query: async (sql) => { calls.push(sql); return { rows: sql === SELECT_CONFIG ? [before] : [] }; } };
    try {
        const result = await aplicar(client, dir, 'MIGRATION', '054', { backupOnly: true });
        assert.equal(result.backup_only, true);
        assert.equal(calls.includes('MIGRATION'), false);
        const content = JSON.parse(fs.readFileSync(result.backup, 'utf8'));
        assert.equal(content.config_sha256, crypto.createHash('sha256').update(JSON.stringify(content.rows)).digest('hex'));
        await assert.rejects(() => aplicar(client, dir, 'MIGRATION', '054', { expectedBackupHash: '0'.repeat(64) }), /cambió/);
        assert.equal(calls.includes('MIGRATION'), false);
        assert.equal(calls.at(-1), 'ROLLBACK');
        assert.equal(fs.readdirSync(dir).length, 1);
    } finally { for (const file of fs.readdirSync(dir)) fs.unlinkSync(path.join(dir, file)); fs.rmdirSync(dir); }
});

test('055 valida selector y opciones; no admite estándar como fallback', () => {
    const r = { config_tabla: { procedimiento_cbr_variantes: true, general_fields: [{ key: 'variante_cbr',
        input_config: { control: 'select', options: ['Estándar', 'Anillo', 'Inalterada', 'A25'] } }] } };
    assert.equal(verificarCbr(r), true);
    r.config_tabla.general_fields[0].input_config.options = ['Estándar'];
    assert.throws(() => verificarCbr(r), /Opciones/);
    r.config_tabla.general_fields = [];
    assert.throws(() => verificarCbr(r), /Selector/);
});

test('055 no muta si falta selector histórico y rechaza migración arbitraria', async () => {
    const calls = [];
    const client = { query: async (sql) => { calls.push(sql); return { rows: sql === SELECT_CONFIG ? [row(false)] : [] }; } };
    await assert.rejects(() => aplicar(client, os.tmpdir(), 'MIGRATION', '055'), /selector/);
    assert.equal(calls.includes('MIGRATION'), false);
    assert.equal(calls.at(-1), 'ROLLBACK');
    await assert.rejects(() => aplicar(client, os.tmpdir(), 'MIGRATION', '999'), /permitida/);
});

test('055 respaldo CBR y doble aplicación validada', async () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'cbr055-test-'));
    let current = { config_tabla: { general_fields: [{ key: 'variante_cbr' }] } };
    let updates = 0;
    const client = { query: async (sql, params) => {
        if (sql === SELECT_CONFIG) { assert.deepEqual(params, ['cbr']); return { rows: [current] }; }
        if (sql === 'MIGRATION') {
            assert.equal(fs.readdirSync(dir).length, 1);
            updates++;
            current = { config_tabla: { procedimiento_cbr_variantes: true, general_fields: [{ key: 'variante_cbr',
                input_config: { control: 'select', options: ['Estándar', 'Anillo', 'Inalterada', 'A25'] } }] } };
        }
        return { rows: [] };
    } };
    try {
        const result = await aplicar(client, dir, 'MIGRATION', '055');
        assert.equal(result.verified, true); assert.equal(updates, 2);
        assert.match(path.basename(result.backup), /^tipo_ensayo_cbr_055_/);
    } finally { for (const file of fs.readdirSync(dir)) fs.unlinkSync(path.join(dir, file)); fs.rmdirSync(dir); }
});

test('verificación detecta gate, campos, fórmula obsoleta y duplicados', () => {
    assert.equal(verificar(row()), true);
    assert.throws(() => verificar(row(false)), /Gate/);
    const duplicate = row(); duplicate.config_tabla.general_fields.push({ key: 'retenido_n4' });
    assert.throws(() => verificar(duplicate), /duplicado/);
    const old = row(); old.config_calculos['results.metodo_abc'] = '=old';
    assert.throws(() => verificar(old), /antigua/);
});

test('respaldo precede a mutación, doble aplicación idempotente y commit', async () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'proctor054-test-'));
    const calls = []; let current = row(false);
    const client = { query: async (sql) => {
        calls.push(sql);
        if (sql === SELECT_CONFIG) return { rows: [current] };
        if (sql === 'MIGRATION') {
            assert.equal(fs.readdirSync(dir).length, 1);
            const backup = JSON.parse(fs.readFileSync(path.join(dir, fs.readdirSync(dir)[0]), 'utf8'));
            assert.equal(backup.rows[0].config_tabla.procedimiento_proctor_abc, false);
            current = row();
        }
        return { rows: [] };
    } };
    try {
        const result = await aplicar(client, dir, 'MIGRATION');
        assert.equal(result.verified, true);
        assert.equal(calls.filter((sql) => sql === 'MIGRATION').length, 2);
        assert.equal(calls.at(-1), 'COMMIT');
    } finally { for (const file of fs.readdirSync(dir)) fs.unlinkSync(path.join(dir, file)); fs.rmdirSync(dir); }
});

test('verificación fallida revierte y conserva respaldo', async () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'proctor054-test-'));
    const calls = [];
    const client = { query: async (sql) => { calls.push(sql); return { rows: sql === SELECT_CONFIG ? [row(false)] : [] }; } };
    try {
        await assert.rejects(() => aplicar(client, dir, 'MIGRATION'), /Gate/);
        assert.equal(calls.at(-1), 'ROLLBACK');
        assert.equal(fs.readdirSync(dir).length, 1);
        assert.equal(calls.includes('COMMIT'), false);
    } finally { for (const file of fs.readdirSync(dir)) fs.unlinkSync(path.join(dir, file)); fs.rmdirSync(dir); }
});
