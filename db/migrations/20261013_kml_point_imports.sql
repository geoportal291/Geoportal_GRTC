-- Registro de procedencia y respaldo de retiradas KML. Aplicar con el proceso de migraciones; no se ejecuta desde la API.
CREATE TABLE IF NOT EXISTS kml_point_imports (
 id bigserial PRIMARY KEY, tramo_id integer NOT NULL REFERENCES progresivas(id),
 kml_id integer REFERENCES kml_trazados(id), filename text NOT NULL,
 created_by integer, created_at timestamptz NOT NULL DEFAULT now(), retired_at timestamptz
);
CREATE TABLE IF NOT EXISTS kml_point_import_items (
 import_id bigint NOT NULL REFERENCES kml_point_imports(id), progresiva_id integer NOT NULL,
 created boolean NOT NULL, snapshot jsonb NOT NULL,
 PRIMARY KEY(import_id, progresiva_id)
);
CREATE TABLE IF NOT EXISTS kml_point_retirement_backups (
 id bigserial PRIMARY KEY, tramo_id integer NOT NULL, import_key text NOT NULL,
 created_by integer, created_at timestamptz NOT NULL DEFAULT now(),
 payload jsonb NOT NULL
);
