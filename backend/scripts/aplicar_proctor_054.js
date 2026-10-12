/** Migraciones 054/055 con respaldo obligatorio. Sin --apply no abre conexión. */
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const MIGRATION = path.resolve(__dirname, '../../db/migrations/054_proctor_abc_procedimiento_validado.sql');
const MIGRACIONES = {
    '054': { key: 'proctor', file: MIGRATION },
    '055': { key: 'cbr', file: path.resolve(__dirname, '../../db/migrations/055_cbr_variantes_procedimiento_web.sql') },
};
const SELECT_CONFIG = 'SELECT * FROM tipo_ensayo WHERE config_key = $1 FOR UPDATE';

function verificar(row) {
    if (!row) throw new Error('Falta el tipo Proctor');
    if (row.config_tabla?.procedimiento_proctor_abc !== true) throw new Error('Gate ABC ausente');
    const fields = row.config_tabla.general_fields;
    if (!Array.isArray(fields)) throw new Error('general_fields debe ser un arreglo');
    for (const key of ['retenido_n4', 'metodo_especificado']) {
        if (fields.filter((field) => field.key === key).length !== 1) throw new Error(`Campo inválido o duplicado: ${key}`);
    }
    if (Object.hasOwn(row.config_calculos || {}, 'results.metodo_abc')) throw new Error('Persiste la fórmula ABC antigua');
    const groups = row.results_config?.groups || [];
    if (groups.filter((group) => group.fields?.some((field) => field.name === 'results.proctor_abc.metodo')).length !== 1) {
        throw new Error('Grupo ABC ausente o duplicado');
    }
    return true;
}

function verificarCbr(row) {
    if (row?.config_tabla?.procedimiento_cbr_variantes !== true) throw new Error('Gate CBR variantes ausente');
    const fields = row.config_tabla.general_fields;
    if (!Array.isArray(fields)) throw new Error('general_fields debe ser un arreglo');
    const selectors = fields.filter((field) => field.key === 'variante_cbr');
    if (selectors.length !== 1) throw new Error('Selector CBR ausente o duplicado');
    if (selectors[0].input_config?.control !== 'select'
        || JSON.stringify(selectors[0].input_config.options) !== JSON.stringify(['Estándar', 'Anillo', 'Inalterada', 'A25'])) {
        throw new Error('Opciones CBR no coinciden con el procedimiento aprobado');
    }
    return true;
}

async function aplicar(client, backupDir, migration, migrationId = '054', options = {}) {
    const spec = MIGRACIONES[migrationId];
    if (!spec) throw new Error('Migración no permitida');
    const validate = migrationId === '055' ? verificarCbr : verificar;
    migration = migration ?? fs.readFileSync(spec.file, 'utf8');
    await client.query('BEGIN');
    try {
        await client.query("SET LOCAL lock_timeout = '5s'");
        await client.query("SET LOCAL statement_timeout = '30s'");
        const before = await client.query(SELECT_CONFIG, [spec.key]);
        if (before.rows.length !== 1) throw new Error('Se requiere exactamente un tipo Proctor');
        const row = before.rows[0];
        const configHash = crypto.createHash('sha256').update(JSON.stringify(before.rows)).digest('hex');
        if (options.expectedBackupHash && options.expectedBackupHash !== configHash) throw new Error('La configuración cambió desde el respaldo descargado');
        if (!Array.isArray(row.config_tabla?.general_fields)) throw new Error('Configuración incompatible: general_fields no es arreglo');
        if (migrationId === '055' && row.config_tabla.general_fields.filter((field) => field.key === 'variante_cbr').length !== 1) {
            throw new Error('055 requiere exactamente un selector variante_cbr existente');
        }
        const resolvedBackup = path.resolve(backupDir);
        fs.mkdirSync(resolvedBackup, { recursive: true });
        const backup = path.join(resolvedBackup, `tipo_ensayo_${spec.key}_${migrationId}_${Date.now()}_${crypto.randomBytes(4).toString('hex')}.json`);
        const fd = fs.openSync(backup, 'wx', 0o600);
        try {
            fs.writeFileSync(fd, JSON.stringify({ created_at: new Date().toISOString(), migration: path.basename(spec.file),
                migration_sha256: crypto.createHash('sha256').update(migration).digest('hex'), config_sha256: configHash, rows: before.rows }, null, 2));
            fs.fsyncSync(fd);
        } finally { fs.closeSync(fd); }
        if (options.backupOnly) {
            await client.query('COMMIT');
            return { backup, config_sha256: configHash, backup_only: true };
        }
        await client.query(migration);
        const after = await client.query(SELECT_CONFIG, [spec.key]);
        if (after.rows.length !== 1) throw new Error('Cantidad de tipos Proctor alterada durante migración');
        validate(after.rows[0]);
        // Reaplicar dentro de la misma transacción demuestra idempotencia efectiva.
        await client.query(migration);
        const repeated = await client.query(SELECT_CONFIG, [spec.key]);
        if (repeated.rows.length !== 1) throw new Error('Cantidad de tipos Proctor alterada al verificar idempotencia');
        validate(repeated.rows[0]);
        if (JSON.stringify(after.rows) !== JSON.stringify(repeated.rows)) throw new Error('La migración no es idempotente');
        await client.query('COMMIT');
        return { backup, config_sha256: configHash, verified: true };
    } catch (error) {
        await client.query('ROLLBACK');
        throw error;
    }
}

async function main() {
    const migrationPos = process.argv.indexOf('--migration');
    const migrationId = migrationPos < 0 ? '054' : process.argv[migrationPos + 1];
    if (!MIGRACIONES[migrationId]) throw new Error('Migración no permitida');
    const backupOnly = process.argv.includes('--backup-only');
    if (!process.argv.includes('--apply') && !backupOnly) {
        console.log(`Preparado: ${migrationId}; no se abrió conexión. Para ejecutar: --migration ${migrationId} --apply --backup-dir RUTA (DATABASE_URL en entorno).`);
        return;
    }
    const pos = process.argv.indexOf('--backup-dir');
    if (!process.env.DATABASE_URL || pos < 0 || !process.argv[pos + 1]) throw new Error('Se requieren DATABASE_URL y --backup-dir');
    const hashPos = process.argv.indexOf('--expected-backup-hash');
    const expectedBackupHash = hashPos < 0 ? null : process.argv[hashPos + 1];
    if (!backupOnly && !/^[a-f0-9]{64}$/.test(expectedBackupHash || '')) throw new Error('Para aplicar se requiere hash del respaldo previamente descargado');
    if (backupOnly && process.argv.includes('--apply')) throw new Error('Seleccione respaldo o aplicación, no ambos');
    const { Client } = require('pg');
    const client = new Client({ connectionString: process.env.DATABASE_URL });
    try {
        await client.connect();
        const result = await aplicar(client, process.argv[pos + 1], undefined, migrationId, { backupOnly, expectedBackupHash });
        console.log(JSON.stringify({ migration: migrationId, ...result }));
    } finally { await client.end(); }
}

if (require.main === module) main().catch(() => {
    // Los mensajes del driver pueden incluir host/usuario. No imprimirlos.
    console.error('No se completó la migración. Si la transacción inició, se revirtió. Revise conectividad y respaldo con el administrador.');
    process.exitCode = 1;
});
module.exports = { verificar, verificarCbr, aplicar, SELECT_CONFIG };
