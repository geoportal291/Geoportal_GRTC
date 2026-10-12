-- 2026-10-12 08:58 America/Lima - CBR variantes: selector y motor V1 de capturas separadas, no ejecutada.
-- Preserva datos y resultados históricos. Requiere frontend/worker compatibles antes de aplicar.
UPDATE tipo_ensayo
SET config_tabla = jsonb_set(
  jsonb_set(config_tabla,'{general_fields}',
    COALESCE((SELECT jsonb_agg(CASE WHEN field->>'key'='variante_cbr'
      THEN field || '{"type":"text","label":"Procedimiento CBR","input_config":{"control":"select","options":["Estándar","Anillo","Inalterada","A25"]}}'::jsonb
      ELSE field END ORDER BY position)
      FROM jsonb_array_elements(COALESCE(config_tabla->'general_fields','[]'::jsonb)) WITH ORDINALITY AS item(field,position)), '[]'::jsonb)),
  '{procedimiento_cbr_variantes}','true'::jsonb)
WHERE config_key='cbr' AND NOT COALESCE((config_tabla->>'procedimiento_cbr_variantes')::boolean,false)
AND EXISTS (SELECT 1 FROM jsonb_array_elements(COALESCE(config_tabla->'general_fields','[]'::jsonb)) field
 WHERE field->>'key'='variante_cbr');
