-- Estimaciones y proyecciones de población del INEC (Censo 2022, revisión 2024), hoja 3.4:
-- cantón × edad simple × área × sexo, 2010–2035 (docs/fuentes/inec_proyecciones.md).

CREATE TABLE IF NOT EXISTS staging_hogares.poblacion_proyeccion (
    revision             TEXT NOT NULL,
    codigo_canton        CHAR(4) NOT NULL,
    canton_nombre        TEXT NOT NULL,
    anio                 SMALLINT NOT NULL,
    area                 TEXT NOT NULL CHECK (area IN ('Urbano', 'Rural')),
    sexo                 TEXT NOT NULL CHECK (sexo IN ('Hombre', 'Mujer')),
    edad                 TEXT NOT NULL,
    tipo_cifra           TEXT NOT NULL CHECK (tipo_cifra IN ('ESTIMACION', 'PROYECCION')),
    poblacion_n          INT NOT NULL CHECK (poblacion_n >= 0),
    source_file          TEXT NOT NULL,
    fecha_carga          TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_actualizacion  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (revision, codigo_canton, anio, area, sexo, edad)
);

CREATE TABLE IF NOT EXISTS hogares.fact_poblacion_anual (
    ubicacion_id  INT NOT NULL REFERENCES hogares.dim_ubicacion_reportada,
    fecha_id      INT NOT NULL REFERENCES ref.dim_fecha,
    area          TEXT NOT NULL CHECK (area IN ('Urbano', 'Rural')),
    sexo          TEXT NOT NULL CHECK (sexo IN ('Hombre', 'Mujer')),
    edad          TEXT NOT NULL,
    edad_simple   SMALLINT NOT NULL,
    revision      TEXT NOT NULL,
    tipo_cifra    TEXT NOT NULL CHECK (tipo_cifra IN ('ESTIMACION', 'PROYECCION')),
    poblacion_n   INT NOT NULL CHECK (poblacion_n >= 0),
    source_file   TEXT NOT NULL,
    fecha_carga   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (ubicacion_id, fecha_id, area, sexo, edad, revision)
);
CREATE INDEX IF NOT EXISTS fact_poblacion_anual_fecha_idx ON hogares.fact_poblacion_anual (fecha_id);

COMMENT ON TABLE hogares.fact_poblacion_anual IS 'Población estimada (2010–2022) y proyectada (2023–2035) por cantón, edad simple, área y sexo. Fuente: INEC, Estimaciones y Proyecciones de Población, Censo 2022 revisión 2024, hoja 3.4. Valores al 30 de junio de cada año; fecha_id usa el 31-dic del año por convención del contrato. Anual.';
COMMENT ON COLUMN hogares.fact_poblacion_anual.ubicacion_id IS 'Cantón publicado por el INEC (dim_ubicacion_reportada, nivel CANTON).';
COMMENT ON COLUMN hogares.fact_poblacion_anual.fecha_id IS 'Año de referencia como 31-dic (AAAA1231). La cifra corresponde al 30 de junio de ese año.';
COMMENT ON COLUMN hogares.fact_poblacion_anual.area IS 'Área de residencia literal: Urbano o Rural. El INEC advierte que el área es una estimación derivada de las proyecciones cantonales.';
COMMENT ON COLUMN hogares.fact_poblacion_anual.sexo IS 'Hombre o Mujer (el total no se guarda; es la suma).';
COMMENT ON COLUMN hogares.fact_poblacion_anual.edad IS 'Edad literal de la fuente: 0 … 99 y "100 y más".';
COMMENT ON COLUMN hogares.fact_poblacion_anual.edad_simple IS 'Edad en años; 100 representa "100 y más".';
COMMENT ON COLUMN hogares.fact_poblacion_anual.revision IS 'Revisión de las proyecciones (carpeta de la fuente: revision_2024_areas → 2024).';
COMMENT ON COLUMN hogares.fact_poblacion_anual.tipo_cifra IS 'ESTIMACION (2010–2022) o PROYECCION (2023–2035), según el encabezado de la hoja.';
COMMENT ON COLUMN hogares.fact_poblacion_anual.poblacion_n IS 'Número de personas.';
COMMENT ON COLUMN hogares.fact_poblacion_anual.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_poblacion_anual.fecha_carga IS 'Momento de la carga.';

CREATE OR REPLACE VIEW hogares.vw_poblacion_canton_anio AS
SELECT u.canton_id, f.fecha_id, f.revision, f.tipo_cifra,
       sum(f.poblacion_n) AS poblacion_n,
       sum(f.poblacion_n) FILTER (WHERE f.area = 'Urbano') AS poblacion_urbana_n,
       sum(f.poblacion_n) FILTER (WHERE f.area = 'Rural') AS poblacion_rural_n
FROM hogares.fact_poblacion_anual f
JOIN hogares.dim_ubicacion_reportada u USING (ubicacion_id)
GROUP BY u.canton_id, f.fecha_id, f.revision, f.tipo_cifra;
COMMENT ON VIEW hogares.vw_poblacion_canton_anio IS 'Población total, urbana y rural por cantón y año (al 30 de junio). Denominador de los indicadores per cápita.';

INSERT INTO meta_hogares.regla_calidad (codigo, descripcion, tabla, severidad, consulta) VALUES
('POB_K1', 'Grano único de la población por cantón, año, área, sexo y edad', 'hogares.fact_poblacion_anual', 'ERROR',
 $q$SELECT ubicacion_id, fecha_id, area, sexo, edad, revision FROM hogares.fact_poblacion_anual
    GROUP BY 1, 2, 3, 4, 5, 6 HAVING count(*) > 1$q$),
('POB_F1', 'Cada cantón tiene los 26 años (2010–2035) × 2 áreas × 2 sexos × 101 edades', 'hogares.fact_poblacion_anual', 'ERROR',
 $q$SELECT ubicacion_id, revision, count(*) AS filas FROM hogares.fact_poblacion_anual
    GROUP BY 1, 2 HAVING count(*) <> 26 * 2 * 2 * 101$q$),
('POB_G1', 'Todos los cantones de la población resuelven contra ref', 'hogares.dim_ubicacion_reportada', 'ERROR',
 $q$SELECT * FROM hogares.dim_ubicacion_reportada
    WHERE fuente = 'inec_proyecciones' AND estado_resolucion <> 'RESUELTA'$q$)
ON CONFLICT (codigo) DO NOTHING;
