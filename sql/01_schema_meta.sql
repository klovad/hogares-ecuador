-- Esquemas del dominio hogares y control de ingesta, corridas y calidad.
--
-- Una sola base para todo el ecosistema (la de benchmark-bancos), con esquemas por capa y
-- dominio (../economia-ecuador-docs/arquitectura_global.md):
--   meta_hogares     control (ETL)                 staging_hogares  datos tipados (ETL)
--   hogares          esquema estrella (consumo)
-- `ref` (fecha, DPA, CIIU) ya existe en la base y su dueño es empresas-ecuador: aquí no se
-- crea ni se modifica, solo se lee. Bancos conserva meta / staging / marts.
-- La fuente de verdad son los archivos en data/raw/**; meta_hogares.source_files registra
-- cada uno con su sha256 y un archivo ya cargado no se reprocesa.

CREATE SCHEMA IF NOT EXISTS meta_hogares;
CREATE SCHEMA IF NOT EXISTS staging_hogares;
CREATE SCHEMA IF NOT EXISTS hogares;

COMMENT ON SCHEMA meta_hogares IS 'Control de ingesta, corridas, migraciones y calidad del dominio hogares. Sin datos de negocio.';
COMMENT ON SCHEMA staging_hogares IS 'Datos de cada fuente de hogares tipados y con llaves resueltas, uno por archivo lógico. No consumir directo.';
COMMENT ON SCHEMA hogares IS 'Esquema estrella del dominio personas y hogares (dim_*, fact_*, vw_*). Geografía, fecha y CIIU en ref.';

-- Mismo DDL que migrate.py::_DDL_REGISTRO.
CREATE TABLE IF NOT EXISTS meta_hogares.schema_migrations (
    archivo     TEXT PRIMARY KEY,
    sha256      TEXT NOT NULL,
    aplicada_en TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS meta_hogares.corrida (
    corrida_id    BIGSERIAL PRIMARY KEY,
    etapa         TEXT NOT NULL,
    fuentes       TEXT[] NOT NULL DEFAULT '{}',
    inicio        TIMESTAMPTZ NOT NULL DEFAULT now(),
    fin           TIMESTAMPTZ,
    estado        TEXT NOT NULL DEFAULT 'EN CURSO'
                  CHECK (estado IN ('EN CURSO', 'OK', 'CON ERRORES', 'FALLIDA')),
    codigo_salida SMALLINT
);

-- `fuente` es la clave de registro en src/hogares_ecuador/fuentes/__init__.py y
-- `tipo_reporte` el archivo lógico dentro de la fuente. Sin CHECK de valores: agregar
-- una fuente no requiere migración.
CREATE TABLE IF NOT EXISTS meta_hogares.source_files (
    source_file  TEXT PRIMARY KEY,           -- ruta relativa a data/raw/
    source_hash  TEXT NOT NULL,              -- sha256
    fuente       TEXT NOT NULL,
    tipo_reporte TEXT NOT NULL,
    fecha_corte  DATE NOT NULL,              -- a qué fecha corresponden los datos
    filas        BIGINT,
    corrida_id   BIGINT REFERENCES meta_hogares.corrida,
    loaded_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS source_files_fuente_idx
    ON meta_hogares.source_files (fuente, tipo_reporte, fecha_corte);

-- Cada regla es una consulta que devuelve las filas que FALLAN (docs/calidad_datos.md).
CREATE TABLE IF NOT EXISTS meta_hogares.regla_calidad (
    codigo      TEXT PRIMARY KEY,
    descripcion TEXT NOT NULL,
    tabla       TEXT NOT NULL,
    severidad   TEXT NOT NULL CHECK (severidad IN ('ERROR', 'WARN')),
    consulta    TEXT NOT NULL,
    activa      BOOLEAN NOT NULL DEFAULT true
);

CREATE TABLE IF NOT EXISTS meta_hogares.calidad_resultado (
    corrida_id     BIGINT NOT NULL REFERENCES meta_hogares.corrida,
    codigo         TEXT NOT NULL REFERENCES meta_hogares.regla_calidad,
    filas_fallidas BIGINT NOT NULL,
    muestra        JSONB,                    -- hasta 20 filas fallidas, para diagnóstico
    evaluada_en    TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (corrida_id, codigo)
);

-- Cuarentena: filas cuya llave no resolvió (contrato §5). Nunca un NULL silencioso.
CREATE TABLE IF NOT EXISTS staging_hogares.rechazo (
    rechazo_id   BIGSERIAL PRIMARY KEY,
    corrida_id   BIGINT REFERENCES meta_hogares.corrida,
    fuente       TEXT NOT NULL,
    tipo_reporte TEXT NOT NULL,
    source_file  TEXT NOT NULL,
    fila_num     BIGINT NOT NULL,            -- línea en el archivo original (1 = primera de datos)
    motivo       TEXT NOT NULL,              -- p. ej. 'PARROQUIA_SIN_RESOLVER'
    detalle      TEXT,
    fila         JSONB NOT NULL,             -- fila original, sin transformar
    fecha_carga  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS rechazo_fuente_idx ON staging_hogares.rechazo (fuente, motivo);

COMMENT ON TABLE meta_hogares.source_files IS 'Un registro por archivo descargado y cargado; el sha256 evita reprocesar.';
COMMENT ON COLUMN meta_hogares.source_files.fecha_corte IS 'Fecha a la que corresponden los datos (último día del periodo publicado).';
COMMENT ON TABLE meta_hogares.regla_calidad IS 'Catálogo de reglas de calidad: SQL que devuelve las filas que fallan. ERROR bloquea el refresco del esquema hogares; WARN solo registra.';
COMMENT ON TABLE meta_hogares.calidad_resultado IS 'Resultado de cada regla en cada corrida.';
COMMENT ON TABLE staging_hogares.rechazo IS 'Filas cuya llave no se pudo resolver, con la fila original. No llegan al esquema hogares.';

-- Consumo: el grupo marts_lectura de benchmark-bancos es el rol de lectura del ecosistema.
-- Ve solo el esquema de consumo de este repo (hogares), nunca staging_hogares ni
-- meta_hogares. Si el grupo no existe todavía, lo otorga sql/admin/rol_consumo.sql.
DO $$
BEGIN
    IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'marts_lectura') THEN
        GRANT USAGE ON SCHEMA hogares TO marts_lectura;
        ALTER DEFAULT PRIVILEGES IN SCHEMA hogares GRANT SELECT ON TABLES TO marts_lectura;
    END IF;
END $$;
