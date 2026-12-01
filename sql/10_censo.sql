-- Censo de Población y Vivienda 2022, base cantonal (docs/fuentes/inec_censo_2022.md).
-- Decisión H6: no se sube el microdato (4,3 GB); se guardan conteos por cantón, área,
-- variable y código literal. Los códigos se interpretan con el diccionario oficial del INEC
-- (pendiente de cargar en dim_categoria, fuente inec_censo).

CREATE TABLE IF NOT EXISTS hogares.fact_censo_canton_variable (
    ubicacion_id  INT NOT NULL REFERENCES hogares.dim_ubicacion_reportada,
    censo         SMALLINT NOT NULL,
    area          TEXT NOT NULL,
    unidad        TEXT NOT NULL CHECK (unidad IN ('PERSONA', 'HOGAR', 'VIVIENDA', 'EMIGRANTE', 'FALLECIDO')),
    variable      TEXT NOT NULL,
    codigo        TEXT NOT NULL,
    casos_n       BIGINT NOT NULL CHECK (casos_n > 0),
    source_file   TEXT NOT NULL,
    fecha_carga   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (ubicacion_id, censo, area, unidad, variable, codigo)
);
COMMENT ON TABLE hogares.fact_censo_canton_variable IS 'Conteos del Censo de Población y Vivienda (INEC) por cantón, área, unidad de registro, variable y código literal. Decisión H6: agregados en lugar del microdato. variable = _TOTAL cuenta todos los registros de la unidad. Fuente: BDD_CPV2022_CANT_CSV.zip (base cantonal, sin expansión: es censo).';
COMMENT ON COLUMN hogares.fact_censo_canton_variable.ubicacion_id IS 'Cantón (columna CANTON del censo).';
COMMENT ON COLUMN hogares.fact_censo_canton_variable.censo IS 'Año del censo (2022).';
COMMENT ON COLUMN hogares.fact_censo_canton_variable.area IS 'Columna AUR literal del censo (1 y 2; ver diccionario del INEC).';
COMMENT ON COLUMN hogares.fact_censo_canton_variable.unidad IS 'Archivo de origen: PERSONA (Población), HOGAR, VIVIENDA, EMIGRANTE (Emigración), FALLECIDO (Mortalidad).';
COMMENT ON COLUMN hogares.fact_censo_canton_variable.variable IS 'Nombre literal de la variable del censo (p. ej. NBI, CONDACT, DEF_HAB) o _TOTAL.';
COMMENT ON COLUMN hogares.fact_censo_canton_variable.codigo IS 'Código literal de la categoría; vacío cuando la fuente lo deja en blanco (no aplica).';
COMMENT ON COLUMN hogares.fact_censo_canton_variable.casos_n IS 'Número de registros (personas, hogares, viviendas, emigrantes o fallecidos).';
COMMENT ON COLUMN hogares.fact_censo_canton_variable.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_censo_canton_variable.fecha_carga IS 'Momento de la carga.';

CREATE OR REPLACE VIEW hogares.vw_censo_poblacion_canton AS
SELECT u.canton_id, f.censo, sum(f.casos_n) AS poblacion_n
FROM hogares.fact_censo_canton_variable f
JOIN hogares.dim_ubicacion_reportada u USING (ubicacion_id)
WHERE f.unidad = 'PERSONA' AND f.variable = '_TOTAL'
GROUP BY u.canton_id, f.censo;
COMMENT ON VIEW hogares.vw_censo_poblacion_canton IS 'Población censada por cantón (total de registros de personas).';

INSERT INTO meta_hogares.regla_calidad (codigo, descripcion, tabla, severidad, consulta) VALUES
('CEN_G1', 'Todos los cantones del censo resuelven contra ref', 'hogares.dim_ubicacion_reportada', 'ERROR',
 $q$SELECT * FROM hogares.dim_ubicacion_reportada WHERE fuente = 'inec_censo' AND estado_resolucion <> 'RESUELTA'$q$),
('CEN_J1', 'En cada cantón, área y unidad, cada variable suma el total de registros', 'hogares.fact_censo_canton_variable', 'ERROR',
 $q$SELECT f.ubicacion_id, f.area, f.unidad, f.variable, sum(f.casos_n) AS suma, t.casos_n AS total
    FROM hogares.fact_censo_canton_variable f
    JOIN hogares.fact_censo_canton_variable t ON t.ubicacion_id = f.ubicacion_id AND t.censo = f.censo
     AND t.area = f.area AND t.unidad = f.unidad AND t.variable = '_TOTAL'
    WHERE f.variable <> '_TOTAL'
    GROUP BY f.ubicacion_id, f.area, f.unidad, f.variable, t.casos_n HAVING sum(f.casos_n) <> t.casos_n$q$)
ON CONFLICT (codigo) DO NOTHING;
