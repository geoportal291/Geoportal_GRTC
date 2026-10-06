/** Referencia explícita de granulometría: no selecciona entre muestras ambiguas. */
function porcentaje(valor) {
    if (valor === null || valor === undefined || valor === '') return null;
    const numero = Number(valor);
    return Number.isFinite(numero) && numero >= 0 && numero <= 100 ? numero : null;
}

function extraerRetenidos(resultado = {}) {
    const tabla = resultado.tables?.granulometria || {};
    const datos = {};
    for (const [tamiz, campo] of [['t4', 'retenido_n4'], ['t3_8', 'retenido_3_8'], ['t3_4', 'retenido_3_4']]) {
        const alias = tamiz === 't4' ? 'malla_04' : tamiz.replace('t', 'malla_');
        const fila = tabla[tamiz] || tabla[alias] || {};
        const acumulado = porcentaje(fila.acum ?? fila.acum_retenido_porcentaje ?? fila.porcRetAcumulado ?? fila.porc_acum
            ?? resultado[`tables.granulometria.${tamiz}.acum`]
            ?? resultado[`tables.granulometria.${tamiz}.acum_retenido_porcentaje`]
            ?? resultado[`tables.granulometria.${alias}.acum_retenido_porcentaje`]
            ?? resultado.granulometria?.acum?.[tamiz]
            ?? resultado.granulometria?.porcRetAcumulado?.[tamiz]);
        const pasa = porcentaje(fila.pasa ?? resultado[`tables.granulometria.${tamiz}.pasa`]
            ?? resultado[`tables.granulometria.${alias}.pasa`] ?? resultado.granulometria?.pasa?.[tamiz]);
        const valor = acumulado ?? (pasa === null ? null : 100 - pasa);
        if (valor !== null) datos[`general_fields.${campo}`] = valor;
    }
    return datos;
}

function construirReferencia(rows) {
    const candidatos = rows.filter((row) => Object.keys(extraerRetenidos(row.resultado)).length === 3);
    if (candidatos.length > 1) return { estado: 'ambigua', datos: {}, advertencias: ['Hay varias granulometrías en el estrato. Confirme la muestra antes de asignar los retenidos.'] };
    if (!candidatos.length) return { estado: rows.length ? 'incompleta' : 'sin_granulometria', datos: {}, advertencias: ['Se necesita una granulometría con retenidos válidos en Nº 4, 3/8″ y 3/4″.'] };
    return { estado: 'disponible', ensayo_id: candidatos[0].id, datos: extraerRetenidos(candidatos[0].resultado), advertencias: [] };
}

module.exports = { extraerRetenidos, construirReferencia };
