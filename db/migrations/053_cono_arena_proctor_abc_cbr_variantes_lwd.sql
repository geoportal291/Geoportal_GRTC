-- ============================================================
-- Migración 053 — Roadmap suelos fase 2
-- Fecha: 2026-09-29
-- Propósito:
--   1) Cono de Arena (MTC E 124): densidad de campo con % de
--      compactación contra la MDS del Proctor de referencia.
--   2) Proctor: campos de % retenido (3/8" y 3/4") y cálculo
--      automático del Método A/B/C (MTC E 115).
--   3) CBR: campo "variante" (Estándar / Inalterada / Anillo / A25).
--   4) LWD: deflectómetro ligero, Evd por medición y promedio.
-- Todo config-driven: sin deploy. Idempotente.
-- ============================================================

CREATE TABLE IF NOT EXISTS backup_tipo_ensayo_20260929 AS SELECT * FROM tipo_ensayo;

-- ------------------------------------------------------------
-- 1) CONO DE ARENA (MTC E 124)
-- ------------------------------------------------------------
INSERT INTO tipo_ensayo (codigo, descripcion, results_config, config_tabla, config_calculos, config_key, config_export_excel, config_graficos, config_importacion, config_normalizacion, config_reporte_pdf)
SELECT 8, 'Densidad de Campo - Cono de Arena (MTC E 124)', $${"groups": [{"title": "Control de Compactación - Cono de Arena", "fields": [{"name": "tables.cono_arena.muestra.peso_arena_hueco", "label": "Arena en el hueco (g)", "digits": 1}, {"name": "tables.cono_arena.muestra.volumen_hueco", "label": "Volumen del hueco (cm³)", "digits": 1}, {"name": "tables.cono_arena.muestra.gamma_humeda", "label": "Densidad húmeda (g/cm³)", "digits": 3}, {"name": "tables.cono_arena.muestra.humedad", "label": "Humedad w (%)", "digits": 2}, {"name": "tables.cono_arena.muestra.gamma_seca", "label": "Densidad seca γd (g/cm³)", "digits": 3}, {"name": "results.compactacion", "label": "% de Compactación (γd/MDS)", "digits": 1}]}]}$$::jsonb, $${"tables": [{"key": "cono_arena", "title": "DENSIDAD DE CAMPO - CONO DE ARENA (MTC E 124)", "transposed": true, "transposed_header_label": "Parámetro", "headers": [{"key": "peso_arena_frasco_lleno", "label": "Peso frasco + arena antes de excavar (g)", "type": "input", "input_config": {"type": "number"}}, {"key": "peso_arena_cono", "label": "Peso de la arena que llena el cono (calibración) (g)", "type": "input", "input_config": {"type": "number"}}, {"key": "peso_frasco_lleno_hueco", "label": "Peso frasco + arena después de excavar (g)", "type": "input", "input_config": {"type": "number"}}, {"key": "peso_molde", "label": "Peso del molde (calibración) (g)", "type": "input", "input_config": {"type": "number"}}, {"key": "peso_molde_arena", "label": "Peso molde + arena (calibración) (g)", "type": "input", "input_config": {"type": "number"}}, {"key": "volumen_molde", "label": "Volumen del molde (cm³)", "type": "input", "input_config": {"type": "number"}}, {"key": "peso_suelo_hueco", "label": "Peso del suelo extraído del hueco (g)", "type": "input", "input_config": {"type": "number"}}, {"key": "tara", "label": "Tara de la cápsula (g)", "type": "input", "input_config": {"type": "number"}}, {"key": "tara_humedo", "label": "Peso cápsula + suelo húmedo (g)", "type": "input", "input_config": {"type": "number"}}, {"key": "tara_seco", "label": "Peso cápsula + suelo seco (g)", "type": "input", "input_config": {"type": "number"}}, {"key": "mds_referencia", "label": "MDS del Proctor de referencia (g/cm³)", "type": "input", "input_config": {"type": "number"}}, {"key": "densidad_arena", "label": "Densidad de la arena ρa (g/cm³)", "type": "calculated", "result_config": {"path": "tables.cono_arena.muestra.densidad_arena"}}, {"key": "peso_arena_hueco", "label": "Peso de la arena en el hueco (g)", "type": "calculated", "result_config": {"path": "tables.cono_arena.muestra.peso_arena_hueco"}}, {"key": "volumen_hueco", "label": "Volumen del hueco (cm³)", "type": "calculated", "result_config": {"path": "tables.cono_arena.muestra.volumen_hueco"}}, {"key": "gamma_humeda", "label": "Densidad húmeda γh (g/cm³)", "type": "calculated", "result_config": {"path": "tables.cono_arena.muestra.gamma_humeda"}}, {"key": "humedad", "label": "Humedad w (%)", "type": "calculated", "result_config": {"path": "tables.cono_arena.muestra.humedad"}}, {"key": "gamma_seca", "label": "Densidad seca γd (g/cm³)", "type": "calculated", "result_config": {"path": "tables.cono_arena.muestra.gamma_seca"}}], "rows": [{"key": "muestra", "label": "Muestra", "cell_overrides": {}}]}], "general_fields": []}$$::jsonb, $${"tables.cono_arena.muestra.densidad_arena": "= (tables.cono_arena.muestra.volumen_molde > 0 ? (tables.cono_arena.muestra.peso_molde_arena - tables.cono_arena.muestra.peso_molde) / tables.cono_arena.muestra.volumen_molde : 0)", "tables.cono_arena.muestra.peso_arena_hueco": "= ((tables.cono_arena.muestra.peso_arena_frasco_lleno - tables.cono_arena.muestra.peso_arena_cono - tables.cono_arena.muestra.peso_frasco_lleno_hueco) > 0 ? tables.cono_arena.muestra.peso_arena_frasco_lleno - tables.cono_arena.muestra.peso_arena_cono - tables.cono_arena.muestra.peso_frasco_lleno_hueco : 0)", "tables.cono_arena.muestra.volumen_hueco": "= (tables.cono_arena.muestra.densidad_arena > 0 ? tables.cono_arena.muestra.peso_arena_hueco / tables.cono_arena.muestra.densidad_arena : 0)", "tables.cono_arena.muestra.gamma_humeda": "= (tables.cono_arena.muestra.volumen_hueco > 0 ? tables.cono_arena.muestra.peso_suelo_hueco / tables.cono_arena.muestra.volumen_hueco : 0)", "tables.cono_arena.muestra.humedad": "= ((tables.cono_arena.muestra.tara_seco - tables.cono_arena.muestra.tara) > 0 ? (tables.cono_arena.muestra.tara_humedo - tables.cono_arena.muestra.tara_seco) / (tables.cono_arena.muestra.tara_seco - tables.cono_arena.muestra.tara) * 100 : 0)", "tables.cono_arena.muestra.gamma_seca": "= ((1 + tables.cono_arena.muestra.humedad / 100) > 0 ? tables.cono_arena.muestra.gamma_humeda / (1 + tables.cono_arena.muestra.humedad / 100) : 0)", "results.compactacion": "= (tables.cono_arena.muestra.mds_referencia > 0 ? tables.cono_arena.muestra.gamma_seca / tables.cono_arena.muestra.mds_referencia * 100 : 0)"}$$::jsonb, 'cono_arena', '[]'::jsonb, '{"charts": []}'::jsonb, '{}'::jsonb, '{}'::jsonb, '{}'::jsonb
WHERE NOT EXISTS (SELECT 1 FROM tipo_ensayo WHERE config_key = 'cono_arena');

-- ------------------------------------------------------------
-- 2) PROCTOR A/B/C: campos de retenidos + fórmula del método
-- ------------------------------------------------------------
UPDATE tipo_ensayo
SET config_tabla = jsonb_set(
      config_tabla,
      '{general_fields}',
      COALESCE(config_tabla->'general_fields', '[]'::jsonb)
        || '[
  {"key": "retenido_3_8", "type": "number", "label": "% retenido acumulado en 3/8\" (de la granulometría)"},
  {"key": "retenido_3_4", "type": "number", "label": "% retenido acumulado en 3/4\" (de la granulometría)"}
]'::jsonb
    )
WHERE config_key = 'proctor'
  AND NOT EXISTS (
    SELECT 1 FROM jsonb_array_elements_text(COALESCE(config_tabla->'general_fields', '[]'::jsonb)) gf
    WHERE gf::text LIKE '%retenido_3_8%'
  );

UPDATE tipo_ensayo
SET config_calculos = config_calculos
  || '{
  "results.metodo_abc": "= (general_fields.retenido_3_8 > 25 ? (general_fields.retenido_3_4 > 30 ? ''C'' : ''B'') : (general_fields.retenido_3_4 > 30 ? ''C'' : ''A''))"
}'::jsonb
WHERE config_key = 'proctor'
  AND NOT (config_calculos ? 'results.metodo_abc');

-- ------------------------------------------------------------
-- 3) CBR: campo variante
-- ------------------------------------------------------------
UPDATE tipo_ensayo
SET config_tabla = jsonb_set(
      config_tabla,
      '{general_fields}',
      COALESCE(config_tabla->'general_fields', '[]'::jsonb)
        || '[
  {"key": "variante_cbr", "type": "text", "label": "Variante del ensayo (Estándar / Inalterada / Anillo / A25)"}
]'::jsonb
    )
WHERE config_key = 'cbr'
  AND NOT EXISTS (
    SELECT 1 FROM jsonb_array_elements_text(COALESCE(config_tabla->'general_fields', '[]'::jsonb)) gf
    WHERE gf::text LIKE '%variante_cbr%'
  );

-- ------------------------------------------------------------
-- 4) LWD (ASTM E 2583): Evd = 1.5 · r · σ / s  (r y s en mm, σ en MPa)
-- ------------------------------------------------------------
INSERT INTO tipo_ensayo (codigo, descripcion, results_config, config_tabla, config_calculos, config_key, config_export_excel, config_graficos, config_importacion, config_normalizacion, config_reporte_pdf)
SELECT 9, 'Deflectómetro Ligero LWD (ASTM E 2583)', $${"groups": [{"title": "Módulo de Deformación LWD", "fields": [{"name": "results.prom_evd", "label": "Evd promedio (MPa)", "digits": 1}, {"name": "results.n_validas", "label": "N° de mediciones válidas", "digits": 0}]}]}$$::jsonb, $${"tables": [{"key": "mediciones", "title": "DEFLECTÓMETRO LIGERO LWD (ASTM E 2583)", "transposed": false, "headers": [{"key": "deflexion_mm", "label": "Deflexión s (mm)", "type": "input", "input_config": {"type": "number"}}, {"key": "evd_mpa", "label": "Evd (MPa)", "type": "calculated", "result_config": {"path": "tables.mediciones.{row_key}.evd_mpa"}}], "rows": [{"key": "l1", "label": "Medición 1", "cell_overrides": {}}, {"key": "l2", "label": "Medición 2", "cell_overrides": {}}, {"key": "l3", "label": "Medición 3", "cell_overrides": {}}, {"key": "l4", "label": "Medición 4", "cell_overrides": {}}, {"key": "l5", "label": "Medición 5", "cell_overrides": {}}]}], "general_fields": [{"key": "radio_placa_mm", "type": "number", "label": "Radio de la placa (mm) — placa 300 mm = 150", "defaultValue": 150}, {"key": "sigma_mpa", "type": "number", "label": "Tensión de impacto σ (MPa) — Zorn estándar = 0.717", "defaultValue": 0.717}]}$$::jsonb, $${"tables.mediciones.l1.evd_mpa": "= (tables.mediciones.l1.deflexion_mm > 0 and general_fields.sigma_mpa > 0 ? 1.5 * general_fields.radio_placa_mm * general_fields.sigma_mpa / tables.mediciones.l1.deflexion_mm : 0)", "tables.mediciones.l2.evd_mpa": "= (tables.mediciones.l2.deflexion_mm > 0 and general_fields.sigma_mpa > 0 ? 1.5 * general_fields.radio_placa_mm * general_fields.sigma_mpa / tables.mediciones.l2.deflexion_mm : 0)", "tables.mediciones.l3.evd_mpa": "= (tables.mediciones.l3.deflexion_mm > 0 and general_fields.sigma_mpa > 0 ? 1.5 * general_fields.radio_placa_mm * general_fields.sigma_mpa / tables.mediciones.l3.deflexion_mm : 0)", "tables.mediciones.l4.evd_mpa": "= (tables.mediciones.l4.deflexion_mm > 0 and general_fields.sigma_mpa > 0 ? 1.5 * general_fields.radio_placa_mm * general_fields.sigma_mpa / tables.mediciones.l4.deflexion_mm : 0)", "tables.mediciones.l5.evd_mpa": "= (tables.mediciones.l5.deflexion_mm > 0 and general_fields.sigma_mpa > 0 ? 1.5 * general_fields.radio_placa_mm * general_fields.sigma_mpa / tables.mediciones.l5.deflexion_mm : 0)", "_intermediate.evd_sum": "= (tables.mediciones.l1.evd_mpa > 0 ? tables.mediciones.l1.evd_mpa : 0) + (tables.mediciones.l2.evd_mpa > 0 ? tables.mediciones.l2.evd_mpa : 0) + (tables.mediciones.l3.evd_mpa > 0 ? tables.mediciones.l3.evd_mpa : 0) + (tables.mediciones.l4.evd_mpa > 0 ? tables.mediciones.l4.evd_mpa : 0) + (tables.mediciones.l5.evd_mpa > 0 ? tables.mediciones.l5.evd_mpa : 0)", "_intermediate.evd_count": "= (tables.mediciones.l1.evd_mpa > 0 ? 1 : 0) + (tables.mediciones.l2.evd_mpa > 0 ? 1 : 0) + (tables.mediciones.l3.evd_mpa > 0 ? 1 : 0) + (tables.mediciones.l4.evd_mpa > 0 ? 1 : 0) + (tables.mediciones.l5.evd_mpa > 0 ? 1 : 0)", "results.prom_evd": "= (_intermediate.evd_count > 0 ? _intermediate.evd_sum / _intermediate.evd_count : 0)", "results.n_validas": "= _intermediate.evd_count"}$$::jsonb, 'lwd', '[]'::jsonb, '{"charts": []}'::jsonb, '{}'::jsonb, '{}'::jsonb, '{}'::jsonb
WHERE NOT EXISTS (SELECT 1 FROM tipo_ensayo WHERE config_key = 'lwd');

-- Verificación
SELECT config_key, codigo, descripcion FROM tipo_ensayo ORDER BY codigo;
