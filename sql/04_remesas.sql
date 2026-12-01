-- BCE: remesas de trabajadores por parroquia y por entidad (docs/fuentes/bce_remesas.md).

CREATE TABLE IF NOT EXISTS staging_hogares.remesas_ubicacion (
    anio                 SMALLINT NOT NULL,
    mes                  SMALLINT NOT NULL CHECK (mes BETWEEN 1 AND 12),
    tipo_transaccion     TEXT NOT NULL,
    tipo_entidad         TEXT NOT NULL,
    continente           TEXT NOT NULL,
    codigo_pais          CHAR(3) NOT NULL,
    pais                 TEXT NOT NULL,
    region               TEXT NOT NULL,
    codigo_canton        CHAR(4) NOT NULL,
    canton_nombre        TEXT NOT NULL,
    codigo_parroquia     CHAR(6) NOT NULL,
    parroquia_nombre     TEXT NOT NULL,
    sector               TEXT NOT NULL,
    monto_usd            NUMERIC(18, 2) NOT NULL,
    giros_n              INT NOT NULL,
    source_file          TEXT NOT NULL,
    fecha_carga          TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_actualizacion  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (anio, mes, tipo_transaccion, tipo_entidad, codigo_pais, codigo_parroquia, sector)
);

CREATE TABLE IF NOT EXISTS staging_hogares.remesas_entidad (
    anio                 SMALLINT NOT NULL,
    mes                  SMALLINT NOT NULL CHECK (mes BETWEEN 1 AND 12),
    tipo_transaccion     TEXT NOT NULL,
    tipo_entidad         TEXT NOT NULL,
    entidad              TEXT NOT NULL,
    monto_usd            NUMERIC(18, 2) NOT NULL,
    giros_n              INT NOT NULL,
    source_file          TEXT NOT NULL,
    fecha_carga          TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_actualizacion  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (anio, mes, tipo_transaccion, tipo_entidad, entidad)
);

CREATE TABLE IF NOT EXISTS hogares.dim_entidad_remesa (
    entidad_remesa_id  SERIAL PRIMARY KEY,
    tipo_entidad       TEXT NOT NULL,
    entidad            TEXT NOT NULL,
    UNIQUE (tipo_entidad, entidad)
);
COMMENT ON TABLE hogares.dim_entidad_remesa IS 'Entidades que pagan o envían remesas, con el nombre literal del BCE (sin RUC; el cruce con marts.dim_entidad de bancos requiere una equivalencia revisada a mano).';
COMMENT ON COLUMN hogares.dim_entidad_remesa.tipo_entidad IS 'Literal del BCE: REMESADORAS, BANCOS, COOPERATIVAS DE AHORRO - CRÉDITO Y MUTUALISTAS.';
COMMENT ON COLUMN hogares.dim_entidad_remesa.entidad IS 'Nombre literal de la entidad.';

CREATE TABLE IF NOT EXISTS hogares.fact_remesas_mes (
    fecha_id          INT NOT NULL REFERENCES ref.dim_fecha,
    ubicacion_id      INT NOT NULL REFERENCES hogares.dim_ubicacion_reportada,
    codigo_pais       CHAR(3) NOT NULL,
    pais              TEXT NOT NULL,
    tipo_transaccion  TEXT NOT NULL CHECK (tipo_transaccion IN ('RECIBIDAS', 'ENVIADAS')),
    tipo_entidad      TEXT NOT NULL,
    sector            TEXT NOT NULL CHECK (sector IN ('URBANO', 'RURAL')),
    monto_usd         NUMERIC(18, 2) NOT NULL CHECK (monto_usd >= 0),
    giros_n           INT NOT NULL CHECK (giros_n >= 0),
    source_file       TEXT NOT NULL,
    fecha_carga       TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (fecha_id, ubicacion_id, codigo_pais, tipo_transaccion, tipo_entidad, sector)
);
COMMENT ON TABLE hogares.fact_remesas_mes IS 'Remesas de trabajadores recibidas y enviadas por mes, parroquia, país de origen o destino, tipo de entidad y sector. Fuente: BCE, BDD_Remesas_de_trabajadores.csv. Mensual, publicado cada trimestre; cobertura desde 2025-01.';
COMMENT ON COLUMN hogares.fact_remesas_mes.fecha_id IS 'Último día del mes (AAAAMMDD).';
COMMENT ON COLUMN hogares.fact_remesas_mes.ubicacion_id IS 'Parroquia publicada por el BCE (dim_ubicacion_reportada, nivel PARROQUIA). Las parroquias urbanas vienen separadas.';
COMMENT ON COLUMN hogares.fact_remesas_mes.codigo_pais IS 'Código ISO 3166-1 numérico del país, literal del BCE. FK a ref.dim_pais cuando empresas-ecuador la publique.';
COMMENT ON COLUMN hogares.fact_remesas_mes.pais IS 'Nombre literal del país.';
COMMENT ON COLUMN hogares.fact_remesas_mes.tipo_transaccion IS 'RECIBIDAS (desde el exterior hacia la parroquia) o ENVIADAS (desde la parroquia al exterior).';
COMMENT ON COLUMN hogares.fact_remesas_mes.tipo_entidad IS 'Literal del BCE: REMESADORAS, BANCOS, COOPERATIVAS DE AHORRO - CRÉDITO Y MUTUALISTAS.';
COMMENT ON COLUMN hogares.fact_remesas_mes.sector IS 'URBANO o RURAL, literal del BCE.';
COMMENT ON COLUMN hogares.fact_remesas_mes.monto_usd IS 'Monto en dólares.';
COMMENT ON COLUMN hogares.fact_remesas_mes.giros_n IS 'Número de giros.';
COMMENT ON COLUMN hogares.fact_remesas_mes.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_remesas_mes.fecha_carga IS 'Momento de la carga.';

CREATE TABLE IF NOT EXISTS hogares.fact_remesas_entidad_mes (
    fecha_id           INT NOT NULL REFERENCES ref.dim_fecha,
    tipo_transaccion   TEXT NOT NULL CHECK (tipo_transaccion IN ('RECIBIDAS', 'ENVIADAS')),
    entidad_remesa_id  INT NOT NULL REFERENCES hogares.dim_entidad_remesa,
    monto_usd          NUMERIC(18, 2) NOT NULL CHECK (monto_usd >= 0),
    giros_n            INT NOT NULL CHECK (giros_n >= 0),
    source_file        TEXT NOT NULL,
    fecha_carga        TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (fecha_id, tipo_transaccion, entidad_remesa_id)
);
COMMENT ON TABLE hogares.fact_remesas_entidad_mes IS 'Remesas por mes y entidad pagadora o remitente. Fuente: BCE, BDD_Remesas_de_trabajadores_entidad.csv. Mensual, publicado cada trimestre.';
COMMENT ON COLUMN hogares.fact_remesas_entidad_mes.fecha_id IS 'Último día del mes (AAAAMMDD).';
COMMENT ON COLUMN hogares.fact_remesas_entidad_mes.tipo_transaccion IS 'RECIBIDAS o ENVIADAS.';
COMMENT ON COLUMN hogares.fact_remesas_entidad_mes.entidad_remesa_id IS 'Entidad (dim_entidad_remesa).';
COMMENT ON COLUMN hogares.fact_remesas_entidad_mes.monto_usd IS 'Monto en dólares.';
COMMENT ON COLUMN hogares.fact_remesas_entidad_mes.giros_n IS 'Número de giros.';
COMMENT ON COLUMN hogares.fact_remesas_entidad_mes.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_remesas_entidad_mes.fecha_carga IS 'Momento de la carga.';

CREATE OR REPLACE VIEW hogares.vw_remesas_canton_mes AS
SELECT f.fecha_id, u.canton_id, f.tipo_transaccion,
       sum(f.monto_usd) AS monto_usd, sum(f.giros_n) AS giros_n
FROM hogares.fact_remesas_mes f
JOIN hogares.dim_ubicacion_reportada u USING (ubicacion_id)
GROUP BY f.fecha_id, u.canton_id, f.tipo_transaccion;
COMMENT ON VIEW hogares.vw_remesas_canton_mes IS 'Remesas por cantón y mes (las parroquias urbanas y las que no tienen equivalente DPA suman a su cantón). Para cruzar con marts de bancos y con empresas.';

INSERT INTO meta_hogares.regla_calidad (codigo, descripcion, tabla, severidad, consulta) VALUES
('REM_G1', 'Toda ubicación de remesas tiene al menos el cantón resuelto', 'hogares.dim_ubicacion_reportada', 'ERROR',
 $q$SELECT * FROM hogares.dim_ubicacion_reportada WHERE fuente = 'bce_remesas' AND canton_id IS NULL$q$),
('REM_C1', 'El total mensual recibido no varía más de ±30% frente al mes anterior', 'hogares.fact_remesas_mes', 'WARN',
 $q$SELECT fecha_id, total, anterior FROM (
      SELECT fecha_id, sum(monto_usd) AS total,
             lag(sum(monto_usd)) OVER (ORDER BY fecha_id) AS anterior
      FROM hogares.fact_remesas_mes WHERE tipo_transaccion = 'RECIBIDAS' GROUP BY fecha_id) x
    WHERE anterior > 0 AND abs(total / anterior - 1) > 0.30$q$),
('REM_C2', 'El total por entidad coincide con el total por parroquia (±0,5%) en cada mes y transacción', 'hogares.fact_remesas_entidad_mes', 'WARN',
 $q$SELECT e.fecha_id, e.tipo_transaccion, e.total AS por_entidad, u.total AS por_parroquia FROM
      (SELECT fecha_id, tipo_transaccion, sum(monto_usd) total FROM hogares.fact_remesas_entidad_mes GROUP BY 1, 2) e
    JOIN (SELECT fecha_id, tipo_transaccion, sum(monto_usd) total FROM hogares.fact_remesas_mes GROUP BY 1, 2) u
      USING (fecha_id, tipo_transaccion)
    WHERE abs(e.total / nullif(u.total, 0) - 1) > 0.005$q$)
ON CONFLICT (codigo) DO NOTHING;
