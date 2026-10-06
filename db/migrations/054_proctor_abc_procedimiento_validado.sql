-- 2026-10-06 10:40 America/Lima - Proctor ABC basado MTC E115 §§2.2/2.3; no ejecutada.
-- No modifica datos ni resultados de ensayos existentes. Recalcular será explícito.
UPDATE tipo_ensayo
SET config_tabla = jsonb_set(jsonb_set(config_tabla, '{general_fields}',
  COALESCE(config_tabla->'general_fields','[]'::jsonb) ||
  '[{"key":"retenido_n4","type":"number","label":"% retenido acumulado Nº 4 (granulometría)"},
    {"key":"metodo_especificado","type":"text","label":"Método especificado del material","defaultValue":"Automatico",
     "input_config":{"control":"select","options":["Automatico","A","B","C"]}}]'::jsonb),
  '{procedimiento_proctor_abc}','true'::jsonb),
  config_calculos = config_calculos - 'results.metodo_abc',
  results_config = jsonb_set(COALESCE(results_config,'{}'::jsonb),'{groups}',
  COALESCE(results_config->'groups','[]'::jsonb) ||
  '[{"title":"Procedimiento Proctor modificado · MTC E 115","fields":[
    {"name":"results.proctor_abc.metodo","label":"Método"},
    {"name":"results.proctor_abc.diametro_mm","label":"Diámetro nominal del molde (mm)","digits":1},
    {"name":"results.proctor_abc.tamiz_mm","label":"Tamiz de preparación (mm)","digits":2},
    {"name":"results.proctor_abc.capas","label":"Capas","digits":0},
    {"name":"results.proctor_abc.golpes","label":"Golpes por capa","digits":0},
    {"name":"results.proctor_abc.advertencia","label":"Validación del procedimiento"}
  ]}]'::jsonb)
WHERE config_key='proctor' AND NOT COALESCE((config_tabla->>'procedimiento_proctor_abc')::boolean,false);
