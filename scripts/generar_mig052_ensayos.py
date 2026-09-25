# -*- coding: utf-8 -*-
"""
Genera el SQL de la migración 052 (nuevos tipos de ensayo GE/EA/Abrasión)
y lo ejecuta en la BD de producción vía flyctl ssh console.
"""
import io, json, base64, subprocess, sys

# ---------------------------------------------------------------- abrasión
config_tabla_abr = {
    "tables": [{
        "key": "abrasion",
        "title": "RESISTENCIA A LA ABRASIÓN - LOS ÁNGELES (MTC E 207)",
        "headers": [
            {"key": "peso_inicial", "label": "Peso Inicial (g)", "type": "input", "input_config": {"type": "number"}},
            {"key": "peso_final", "label": "Peso Final (g)", "type": "input", "input_config": {"type": "number"}},
            {"key": "perdida_masa", "label": "Pérdida de Masa (g)", "type": "calculated", "result_config": {"path": "tables.abrasion.muestra.perdida_masa"}},
            {"key": "desgaste", "label": "% de Desgaste", "type": "calculated", "result_config": {"path": "tables.abrasion.muestra.desgaste_porc"}},
        ],
        "rows": [{"key": "muestra", "label": "Muestra", "cell_overrides": {}}],
    }],
    "general_fields": [
        {"key": "gradacion", "type": "text", "label": "Gradación (p. ej. A, B, C, D)"},
        {"key": "n_revoluteras", "type": "number", "label": "N° de revoluciones"},
        {"key": "n_billas", "type": "number", "label": "N° de billas"},
    ],
}
calc_abr = {
    "tables.abrasion.muestra.perdida_masa": "= (general_fields.peso_inicial_g > 0 ? general_fields.peso_inicial_g - general_fields.peso_final_g : 0)",
    "tables.abrasion.muestra.desgaste_porc": "= (general_fields.peso_inicial_g > 0 ? (general_fields.peso_inicial_g - general_fields.peso_final_g) / general_fields.peso_inicial_g * 100 : 0)",
    "results.peso_inicial_g": "= general_fields.peso_inicial_g",
    "results.peso_final_g": "= general_fields.peso_final_g",
    "results.desgaste_porc": "= tables.abrasion.muestra.desgaste_porc",
}
# ojo: los inputs de la tabla se guardan en tables.abrasion.muestra.*; los
# general_fields duplican peso inicial/final para el cálculo. Para no exigir
# doble captura, los cálculos leen de la tabla:
calc_abr = {
    "tables.abrasion.muestra.perdida_masa": "= (tables.abrasion.muestra.peso_inicial > 0 ? tables.abrasion.muestra.peso_inicial - tables.abrasion.muestra.peso_final : 0)",
    "tables.abrasion.muestra.desgaste_porc": "= (tables.abrasion.muestra.peso_inicial > 0 ? (tables.abrasion.muestra.peso_inicial - tables.abrasion.muestra.peso_final) / tables.abrasion.muestra.peso_inicial * 100 : 0)",
    "results.desgaste_porc": "= tables.abrasion.muestra.desgaste_porc",
}
results_abr = {"groups": [{
    "title": "Resultados de la Abrasión de los Ángeles",
    "fields": [
        {"name": "tables.abrasion.muestra.perdida_masa", "label": "Pérdida de Masa (g)", "digits": 1},
        {"name": "tables.abrasion.muestra.desgaste_porc", "label": "% de Desgaste (MTC E 207)", "digits": 2},
    ],
}]}

# ------------------------------------------------------- equivalente arena
config_tabla_ea = {
    "tables": [{
        "key": "lecturas",
        "title": "EQUIVALENTE DE ARENA (MTC E 114)",
        "transposed": True,
        "transposed_header_label": "Lectura",
        "headers": [
            {"key": "arcilla_cm", "label": "Lectura de la Arcilla (cm)", "type": "input", "input_config": {"type": "number"}},
            {"key": "arena_cm", "label": "Lectura de la Arena (cm)", "type": "input", "input_config": {"type": "number"}},
        ],
        "rows": [
            {"key": "1", "label": "Lectura 1", "cell_overrides": {}},
            {"key": "2", "label": "Lectura 2", "cell_overrides": {}},
            {"key": "3", "label": "Lectura 3", "cell_overrides": {}},
        ],
    }],
    "general_fields": [],
}
calc_ea = {
    "_intermediate.arc_sum": "= (tables.lecturas.1.arcilla_cm > 0 ? tables.lecturas.1.arcilla_cm : 0) + (tables.lecturas.2.arcilla_cm > 0 ? tables.lecturas.2.arcilla_cm : 0) + (tables.lecturas.3.arcilla_cm > 0 ? tables.lecturas.3.arcilla_cm : 0)",
    "_intermediate.arc_count": "= (tables.lecturas.1.arcilla_cm > 0 ? 1 : 0) + (tables.lecturas.2.arcilla_cm > 0 ? 1 : 0) + (tables.lecturas.3.arcilla_cm > 0 ? 1 : 0)",
    "_intermediate.arena_sum": "= (tables.lecturas.1.arena_cm > 0 ? tables.lecturas.1.arena_cm : 0) + (tables.lecturas.2.arena_cm > 0 ? tables.lecturas.2.arena_cm : 0) + (tables.lecturas.3.arena_cm > 0 ? tables.lecturas.3.arena_cm : 0)",
    "_intermediate.arena_count": "= (tables.lecturas.1.arena_cm > 0 ? 1 : 0) + (tables.lecturas.2.arena_cm > 0 ? 1 : 0) + (tables.lecturas.3.arena_cm > 0 ? 1 : 0)",
    "results.prom_arcilla_cm": "= (_intermediate.arc_count > 0 ? _intermediate.arc_sum / _intermediate.arc_count : 0)",
    "results.prom_arena_cm": "= (_intermediate.arena_count > 0 ? _intermediate.arena_sum / _intermediate.arena_count : 0)",
    "results.ea_porc": "= (results.prom_arcilla_cm > 0 ? results.prom_arena_cm / results.prom_arcilla_cm * 100 : 0)",
}
results_ea = {"groups": [{
    "title": "Resultados del Equivalente de Arena",
    "fields": [
        {"name": "results.prom_arcilla_cm", "label": "Promedio lectura arcilla (cm)", "digits": 2},
        {"name": "results.prom_arena_cm", "label": "Promedio lectura arena (cm)", "digits": 2},
        {"name": "results.ea_porc", "label": "Equivalente de Arena EA (%)", "digits": 1},
    ],
}]}

# ---------------------------------------------------- gravedad específica
headers_ge = [
    {"key": "masa_contenedor", "label": "Masa del contenedor (g)", "type": "input", "input_config": {"type": "number"}},
    {"key": "masa_contenedor_muestra", "label": "Masa contenedor + muestra seca (g)", "type": "input", "input_config": {"type": "number"}},
    {"key": "masa_picnometro_agua", "label": "Masa picnómetro + agua (g)", "type": "input", "input_config": {"type": "number"}},
    {"key": "masa_picnometro_agua_muestra", "label": "Masa picnómetro + agua + muestra (g)", "type": "input", "input_config": {"type": "number"}},
    {"key": "temperatura", "label": "Temperatura del agua (°C)", "type": "input", "input_config": {"type": "number"}},
    {"key": "factor_correccion", "label": "Factor de corrección por T°", "type": "input", "input_config": {"type": "number"}},
    {"key": "masa_muestra_seca", "label": "Masa de la muestra seca (g)", "type": "calculated", "result_config": {"path": "tables.picnometros.{row_key}.masa_muestra_seca"}},
    {"key": "masa_sumergida", "label": "Masa de la muestra sumergida (g)", "type": "calculated", "result_config": {"path": "tables.picnometros.{row_key}.masa_sumergida"}},
    {"key": "masa_desplazada", "label": "Masa del agua desplazada (g)", "type": "calculated", "result_config": {"path": "tables.picnometros.{row_key}.masa_desplazada"}},
    {"key": "ge_corregida", "label": "Gravedad específica (g/cm³)", "type": "calculated", "result_config": {"path": "tables.picnometros.{row_key}.ge_corregida"}},
]
config_tabla_ge = {
    "tables": [{
        "key": "picnometros",
        "title": "GRAVEDAD ESPECÍFICA DE LOS SUELOS - MTC E 113",
        "transposed": True,
        "transposed_header_label": "Parámetro",
        "headers": headers_ge,
        "rows": [
            {"key": "m1", "label": "M-1", "cell_overrides": {}},
            {"key": "m2", "label": "M-2", "cell_overrides": {}},
        ],
    }],
    "general_fields": [],
}
calc_ge = {}
for m in ("m1", "m2"):
    calc_ge.update({
        f"tables.picnometros.{m}.masa_muestra_seca": f"= (tables.picnometros.{m}.masa_contenedor_muestra > 0 ? tables.picnometros.{m}.masa_contenedor_muestra - tables.picnometros.{m}.masa_contenedor : 0)",
        f"tables.picnometros.{m}.masa_sumergida": f"= (tables.picnometros.{m}.masa_picnometro_agua_muestra > 0 ? tables.picnometros.{m}.masa_picnometro_agua_muestra - tables.picnometros.{m}.masa_picnometro_agua : 0)",
        f"tables.picnometros.{m}.masa_desplazada": f"= tables.picnometros.{m}.masa_muestra_seca - tables.picnometros.{m}.masa_sumergida",
        f"tables.picnometros.{m}.ge_temp": f"= (tables.picnometros.{m}.masa_desplazada > 0 ? tables.picnometros.{m}.masa_muestra_seca / tables.picnometros.{m}.masa_desplazada : 0)",
        f"tables.picnometros.{m}.ge_corregida": f"= (tables.picnometros.{m}.ge_temp > 0 ? (tables.picnometros.{m}.factor_correccion > 0 ? tables.picnometros.{m}.ge_temp * tables.picnometros.{m}.factor_correccion : tables.picnometros.{m}.ge_temp) : 0)",
    })
calc_ge.update({
    "_intermediate.ge_sum": "= (tables.picnometros.m1.ge_corregida > 0 ? tables.picnometros.m1.ge_corregida : 0) + (tables.picnometros.m2.ge_corregida > 0 ? tables.picnometros.m2.ge_corregida : 0)",
    "_intermediate.ge_count": "= (tables.picnometros.m1.ge_corregida > 0 ? 1 : 0) + (tables.picnometros.m2.ge_corregida > 0 ? 1 : 0)",
    "results.ge_promedio": "= (_intermediate.ge_count > 0 ? _intermediate.ge_sum / _intermediate.ge_count : 0)",
})
results_ge = {"groups": [{
    "title": "Resultados de la Gravedad Específica",
    "fields": [
        {"name": "tables.picnometros.m1.ge_corregida", "label": "Ge M-1 (g/cm³)", "digits": 3},
        {"name": "tables.picnometros.m2.ge_corregida", "label": "Ge M-2 (g/cm³)", "digits": 3},
        {"name": "results.ge_promedio", "label": "Ge promedio (g/cm³)", "digits": 3},
    ],
}]}

TIPOS = [
    (5, "gravedad_especifica", "Gravedad Específica de los Suelos (MTC E 113)", config_tabla_ge, calc_ge, results_ge),
    (6, "equivalente_arena", "Equivalente de Arena (MTC E 114)", config_tabla_ea, calc_ea, results_ea),
    (7, "abrasion", "Abrasión de los Ángeles (MTC E 207)", config_tabla_abr, calc_abr, results_abr),
]

# ------------------------------------------------------------- SQL (archivo)
sql_parts = ["""-- ============================================================
-- Migración 052 — Nuevos tipos de ensayo: GE, EA, Abrasión
-- Fecha: 2026-09-15
-- Propósito: crear en tipo_ensayo los tipos Gravedad Específica
--   (E113), Equivalente de Arena (E114) y Abrasión de los Ángeles
--   (E207) con su config_tabla/config_calculos/results_config. El
--   motor de la web es config-driven: con estas filas los ensayos se
--   capturan, calculan y grafican sin deploy. Los informes Excel de
--   estos tipos se añadirán después (builder + plantilla).
-- Idempotente: INSERT ... WHERE NOT EXISTS por config_key.
-- ============================================================

CREATE TABLE IF NOT EXISTS backup_tipo_ensayo_20260915 AS SELECT * FROM tipo_ensayo;
"""]
for codigo, key, desc, ctab, ccalc, cres in TIPOS:
    sql_parts.append(f"""
INSERT INTO tipo_ensayo (codigo, descripcion, results_config, config_tabla, config_calculos, config_key, config_export_excel, config_graficos, config_importacion, config_normalizacion, config_reporte_pdf)
SELECT {codigo}, '{desc}', $${json.dumps(cres, ensure_ascii=False)}$$::jsonb, $${json.dumps(ctab, ensure_ascii=False)}$$::jsonb, $${json.dumps(ccalc, ensure_ascii=False)}$$::jsonb, '{key}', '[]'::jsonb, '{{"charts": []}}'::jsonb, '{{}}'::jsonb, '{{}}'::jsonb, '{{}}'::jsonb
WHERE NOT EXISTS (SELECT 1 FROM tipo_ensayo WHERE config_key = '{key}');
""")
sql = "".join(sql_parts)
io.open("db/migrations/052_nuevos_tipos_ensayo_ge_ea_abrasion.sql", "w", encoding="utf-8").write(sql)

# --------------------------------------------------- ejecución por SSH
js = """
const { Pool } = require('pg');
const p = new Pool({ connectionString: process.env.DATABASE_URL, ssl: { rejectUnauthorized: false } });
(async () => {
  const sql = process.env.SQL_MIG;
  await p.query('CREATE TABLE IF NOT EXISTS backup_tipo_ensayo_20260915 AS SELECT * FROM tipo_ensayo');
  await p.query(sql);
  const v = await p.query("SELECT codigo, config_key, descripcion FROM tipo_ensayo ORDER BY codigo");
  console.log('TIPOS:', JSON.stringify(v.rows));
  await p.end();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
"""
js_env = js.replace("process.env.SQL_MIG", json.dumps(sql))
b64 = base64.b64encode(js_env.encode("utf-8")).decode("ascii")
cmd = f"echo {b64} | base64 -d > /tmp/mig052.js && node /tmp/mig052.js && rm /tmp/mig052.js"
r = subprocess.run(["flyctl", "ssh", "console", "-a", "geoportal-backend-setiembre--cied", "-C", cmd],
                   capture_output=True, text=True, timeout=120)
print(r.stdout.strip()[-1200:])
if r.returncode != 0:
    print("STDERR:", r.stderr.strip()[-500:])
    sys.exit(1)
print("SQL de la migración 052 guardado en db/migrations/")
