-- INEC ENEMDU anual y de diciembre (docs/fuentes/inec_enemdu.md). Decisiones H2 (microdato
-- en consumo) y H3 (agregado calculado desde el microdato con fórmula documentada).

CREATE TABLE IF NOT EXISTS hogares.dim_periodo_encuesta (
    periodo_encuesta_id  SERIAL PRIMARY KEY,
    encuesta             TEXT NOT NULL,
    base                 TEXT NOT NULL CHECK (base IN ('ANUAL', 'DICIEMBRE')),
    periodo              TEXT NOT NULL,
    fecha_id             INT NOT NULL REFERENCES ref.dim_fecha,
    version_fexp         TEXT NOT NULL,
    flag_quiebre         BOOLEAN NOT NULL,
    source_file          TEXT NOT NULL,
    UNIQUE (encuesta, base, periodo)
);
COMMENT ON TABLE hogares.dim_periodo_encuesta IS 'Cada base de encuesta cargada (ENEMDU anual = 12 submuestras mensuales con fexp anual; ENEMDU de diciembre = base de pobreza semestral con su propio fexp).';
COMMENT ON COLUMN hogares.dim_periodo_encuesta.encuesta IS 'ENEMDU.';
COMMENT ON COLUMN hogares.dim_periodo_encuesta.base IS 'ANUAL o DICIEMBRE.';
COMMENT ON COLUMN hogares.dim_periodo_encuesta.periodo IS 'AAAA (anual) o AAAAMM (diciembre).';
COMMENT ON COLUMN hogares.dim_periodo_encuesta.fecha_id IS 'Fin del periodo de referencia (31-dic).';
COMMENT ON COLUMN hogares.dim_periodo_encuesta.version_fexp IS 'Generación de los factores de expansión: archivo y fecha de publicación del INEC. No mezclar generaciones distintas en una misma serie.';
COMMENT ON COLUMN hogares.dim_periodo_encuesta.flag_quiebre IS 'true si el periodo cae en sep-2020 – may-2021 (encuesta telefónica y cambio de ponderadores: no comparable).';
COMMENT ON COLUMN hogares.dim_periodo_encuesta.source_file IS 'Archivo de origen, relativo a data/raw/.';

CREATE TABLE IF NOT EXISTS staging_hogares.enemdu_persona (
    base                  TEXT NOT NULL,
    periodo               TEXT NOT NULL,
    id_persona            TEXT NOT NULL,
    id_hogar              TEXT NOT NULL,
    id_vivienda           TEXT NOT NULL,
    periodo_mes           INT NOT NULL,
    codigo_parroquia      CHAR(6) NOT NULL,
    area                  SMALLINT NOT NULL,
    estrato               TEXT NOT NULL,
    upm                   TEXT NOT NULL,
    sexo                  SMALLINT,
    edad                  SMALLINT,
    nivel_instruccion     SMALLINT,
    condact               SMALLINT,
    empleo                BOOLEAN NOT NULL,
    desempleo             BOOLEAN NOT NULL,
    secemp                SMALLINT,
    rama1                 SMALLINT,
    grupo1                SMALLINT,
    clase_ciiu            CHAR(4),
    ingreso_laboral_usd   NUMERIC(14, 4),
    ingreso_laboral_no_informa BOOLEAN NOT NULL,
    ingreso_per_capita_usd NUMERIC(14, 4),
    pobreza               SMALLINT,
    pobreza_extrema       SMALLINT,
    fexp                  NUMERIC(20, 10) NOT NULL,
    source_file           TEXT NOT NULL,
    fecha_carga           TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_actualizacion   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (base, periodo, id_persona)
);

CREATE TABLE IF NOT EXISTS staging_hogares.enemdu_hogar (
    base                 TEXT NOT NULL,
    periodo              TEXT NOT NULL,
    id_hogar             TEXT NOT NULL,
    id_vivienda          TEXT NOT NULL,
    periodo_mes          INT NOT NULL,
    codigo_parroquia     CHAR(6) NOT NULL,
    area                 SMALLINT NOT NULL,
    fexp                 NUMERIC(20, 10) NOT NULL,
    variables            JSONB NOT NULL,
    source_file          TEXT NOT NULL,
    fecha_carga          TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_actualizacion  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (base, periodo, id_hogar)
);

CREATE TABLE IF NOT EXISTS hogares.fact_enemdu_persona (
    periodo_encuesta_id   INT NOT NULL REFERENCES hogares.dim_periodo_encuesta,
    id_persona            TEXT NOT NULL,
    id_hogar              TEXT NOT NULL,
    periodo_mes           INT NOT NULL,
    ubicacion_id          INT NOT NULL REFERENCES hogares.dim_ubicacion_reportada,
    area                  SMALLINT NOT NULL CHECK (area IN (1, 2)),
    estrato               TEXT NOT NULL,
    upm                   TEXT NOT NULL,
    sexo                  SMALLINT,
    edad                  SMALLINT,
    nivel_instruccion     SMALLINT,
    condact               SMALLINT,
    empleo                BOOLEAN NOT NULL,
    desempleo             BOOLEAN NOT NULL,
    secemp                SMALLINT,
    rama1                 SMALLINT,
    grupo1                SMALLINT,
    clase_ciiu            CHAR(4),
    ingreso_laboral_usd   NUMERIC(14, 4),
    ingreso_laboral_no_informa BOOLEAN NOT NULL,
    ingreso_per_capita_usd NUMERIC(14, 4),
    pobreza               SMALLINT CHECK (pobreza IN (0, 1)),
    pobreza_extrema       SMALLINT CHECK (pobreza_extrema IN (0, 1)),
    fexp                  NUMERIC(20, 10) NOT NULL CHECK (fexp > 0),
    source_file           TEXT NOT NULL,
    fecha_carga           TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (periodo_encuesta_id, id_persona)
);
COMMENT ON TABLE hogares.fact_enemdu_persona IS 'Microdato de personas de la ENEMDU (INEC), una fila por persona y base. Decisión H2: está en consumo para cortes del analista; el LLM solo ve fact_indicador_periodo. Toda estimación debe ponderar por fexp y no mezclar bases ni versiones de fexp. Las variables no tipadas aquí siguen en el archivo original (data/raw).';
COMMENT ON COLUMN hogares.fact_enemdu_persona.periodo_encuesta_id IS 'Base y periodo (dim_periodo_encuesta).';
COMMENT ON COLUMN hogares.fact_enemdu_persona.id_persona IS 'Identificador de persona del INEC (id_persona).';
COMMENT ON COLUMN hogares.fact_enemdu_persona.id_hogar IS 'Identificador de hogar del INEC (id_hogar); enlaza con fact_enemdu_hogar.';
COMMENT ON COLUMN hogares.fact_enemdu_persona.periodo_mes IS 'Mes de la submuestra (AAAAMM, columna periodo).';
COMMENT ON COLUMN hogares.fact_enemdu_persona.ubicacion_id IS 'Parroquia (columna ciudad del INEC, con ceros restituidos).';
COMMENT ON COLUMN hogares.fact_enemdu_persona.area IS '1 urbana, 2 rural.';
COMMENT ON COLUMN hogares.fact_enemdu_persona.estrato IS 'Estrato de diseño muestral (para errores estándar).';
COMMENT ON COLUMN hogares.fact_enemdu_persona.upm IS 'Unidad primaria de muestreo (para errores estándar).';
COMMENT ON COLUMN hogares.fact_enemdu_persona.sexo IS 'p02: 1 hombre, 2 mujer.';
COMMENT ON COLUMN hogares.fact_enemdu_persona.edad IS 'p03: edad en años cumplidos.';
COMMENT ON COLUMN hogares.fact_enemdu_persona.nivel_instruccion IS 'nnivins: nivel de instrucción (código INEC).';
COMMENT ON COLUMN hogares.fact_enemdu_persona.condact IS 'Condición de actividad (INEC): 0 menor de 15 años; 1 empleo adecuado; 2 subempleo por insuficiencia de tiempo; 3 subempleo por insuficiencia de ingresos; 4 otro empleo no pleno; 5 empleo no remunerado; 6 empleo no clasificado; 7 desempleo abierto; 8 desempleo oculto; 9 inactivo.';
COMMENT ON COLUMN hogares.fact_enemdu_persona.empleo IS 'empleo = 1 en la fuente (condact 1–6).';
COMMENT ON COLUMN hogares.fact_enemdu_persona.desempleo IS 'desempleo = 1 en la fuente (condact 7–8).';
COMMENT ON COLUMN hogares.fact_enemdu_persona.secemp IS 'Sectorización de los empleados (código INEC).';
COMMENT ON COLUMN hogares.fact_enemdu_persona.rama1 IS 'Rama de actividad agregada del INEC (código 1–21).';
COMMENT ON COLUMN hogares.fact_enemdu_persona.grupo1 IS 'Grupo de ocupación agregado del INEC.';
COMMENT ON COLUMN hogares.fact_enemdu_persona.clase_ciiu IS 'p40: clase CIIU 4.0 de 4 dígitos sin letra de sección (ceros restituidos); NULL si no trabaja. Se une a ref.dim_actividad por la clase en vw_enemdu_persona_actividad.';
COMMENT ON COLUMN hogares.fact_enemdu_persona.ingreso_laboral_usd IS 'ingrl: ingreso laboral mensual en dólares; NULL si no aplica o si la fuente publica 999999 (no informa).';
COMMENT ON COLUMN hogares.fact_enemdu_persona.ingreso_laboral_no_informa IS 'true si ingrl = 999999 en la fuente.';
COMMENT ON COLUMN hogares.fact_enemdu_persona.ingreso_per_capita_usd IS 'ingpc: ingreso per cápita del hogar en dólares mensuales.';
COMMENT ON COLUMN hogares.fact_enemdu_persona.pobreza IS 'Pobreza por ingresos (1 pobre, 0 no pobre), calculada por el INEC.';
COMMENT ON COLUMN hogares.fact_enemdu_persona.pobreza_extrema IS 'Pobreza extrema por ingresos (1 sí, 0 no), calculada por el INEC.';
COMMENT ON COLUMN hogares.fact_enemdu_persona.fexp IS 'Factor de expansión de la persona en esa base.';
COMMENT ON COLUMN hogares.fact_enemdu_persona.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_enemdu_persona.fecha_carga IS 'Momento de la carga.';

CREATE TABLE IF NOT EXISTS hogares.fact_enemdu_hogar (
    periodo_encuesta_id  INT NOT NULL REFERENCES hogares.dim_periodo_encuesta,
    id_hogar             TEXT NOT NULL,
    id_vivienda          TEXT NOT NULL,
    periodo_mes          INT NOT NULL,
    ubicacion_id         INT NOT NULL REFERENCES hogares.dim_ubicacion_reportada,
    area                 SMALLINT NOT NULL CHECK (area IN (1, 2)),
    fexp                 NUMERIC(20, 10) NOT NULL CHECK (fexp > 0),
    variables            JSONB NOT NULL,
    source_file          TEXT NOT NULL,
    fecha_carga          TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (periodo_encuesta_id, id_hogar)
);
COMMENT ON TABLE hogares.fact_enemdu_hogar IS 'Microdato de vivienda y hogar de la ENEMDU, una fila por hogar y base. Las variables de vivienda (vi*) van literales en variables (JSONB); su significado está en el diccionario del INEC que acompaña la base.';
COMMENT ON COLUMN hogares.fact_enemdu_hogar.periodo_encuesta_id IS 'Base y periodo (dim_periodo_encuesta).';
COMMENT ON COLUMN hogares.fact_enemdu_hogar.id_hogar IS 'Identificador de hogar del INEC.';
COMMENT ON COLUMN hogares.fact_enemdu_hogar.id_vivienda IS 'Identificador de vivienda del INEC.';
COMMENT ON COLUMN hogares.fact_enemdu_hogar.periodo_mes IS 'Mes de la submuestra (AAAAMM).';
COMMENT ON COLUMN hogares.fact_enemdu_hogar.ubicacion_id IS 'Parroquia (columna ciudad).';
COMMENT ON COLUMN hogares.fact_enemdu_hogar.area IS '1 urbana, 2 rural.';
COMMENT ON COLUMN hogares.fact_enemdu_hogar.fexp IS 'Factor de expansión del hogar.';
COMMENT ON COLUMN hogares.fact_enemdu_hogar.variables IS 'Variables de vivienda y hogar literales de la fuente (vi01…), sin traducir.';
COMMENT ON COLUMN hogares.fact_enemdu_hogar.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_enemdu_hogar.fecha_carga IS 'Momento de la carga.';

CREATE TABLE IF NOT EXISTS hogares.fact_indicador_periodo (
    periodo_encuesta_id  INT NOT NULL REFERENCES hogares.dim_periodo_encuesta,
    dominio_id           INT NOT NULL REFERENCES hogares.dim_dominio_estadistico,
    indicador_id         INT NOT NULL REFERENCES hogares.dim_indicador,
    valor                NUMERIC(20, 8) NOT NULL,
    n_muestral           INT NOT NULL,
    fecha_carga          TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (periodo_encuesta_id, dominio_id, indicador_id)
);
COMMENT ON TABLE hogares.fact_indicador_periodo IS 'Indicadores agregados de la ENEMDU por base, dominio e indicador, calculados desde fact_enemdu_persona con la fórmula de dim_indicador (decisión H3). Es la tabla que debe leer el LLM y la que responde preguntas de pobreza y empleo.';
COMMENT ON COLUMN hogares.fact_indicador_periodo.periodo_encuesta_id IS 'Base y periodo.';
COMMENT ON COLUMN hogares.fact_indicador_periodo.dominio_id IS 'Nacional, Urbano o Rural (dim_dominio_estadistico, fuente inec_enemdu).';
COMMENT ON COLUMN hogares.fact_indicador_periodo.indicador_id IS 'Indicador (dim_indicador).';
COMMENT ON COLUMN hogares.fact_indicador_periodo.valor IS 'Valor en la unidad de dim_indicador.unidad.';
COMMENT ON COLUMN hogares.fact_indicador_periodo.n_muestral IS 'Personas de la muestra en el denominador.';
COMMENT ON COLUMN hogares.fact_indicador_periodo.fecha_carga IS 'Momento del cálculo.';

INSERT INTO hogares.dim_indicador (codigo, nombre, unidad, formula, poblacion, fuente) VALUES
('POBLACION_EXPANDIDA_N', 'Población expandida', 'n', 'Σ fexp', 'Todas las personas', 'INEC ENEMDU'),
('POBREZA_PCT', 'Pobreza por ingresos', 'pct', '100 · Σ fexp[pobreza = 1] / Σ fexp[pobreza no nulo]', 'Personas con pobreza calculada por el INEC', 'INEC ENEMDU'),
('POBREZA_EXTREMA_PCT', 'Pobreza extrema por ingresos', 'pct', '100 · Σ fexp[pobreza_extrema = 1] / Σ fexp[pobreza_extrema no nulo]', 'Personas con pobreza calculada por el INEC', 'INEC ENEMDU'),
('TASA_PARTICIPACION_PCT', 'Tasa de participación global', 'pct', '100 · Σ fexp[empleo o desempleo] / Σ fexp[condact ≠ 0]', 'Población en edad de trabajar (15 años y más)', 'INEC ENEMDU'),
('DESEMPLEO_PCT', 'Tasa de desempleo', 'pct', '100 · Σ fexp[desempleo] / Σ fexp[empleo o desempleo]', 'Población económicamente activa', 'INEC ENEMDU'),
('EMPLEO_ADECUADO_PCT', 'Tasa de empleo adecuado', 'pct', '100 · Σ fexp[condact = 1] / Σ fexp[empleo o desempleo]', 'Población económicamente activa', 'INEC ENEMDU'),
('INGRESO_PC_PROMEDIO_USD', 'Ingreso per cápita promedio', 'usd', 'Σ fexp·ingpc / Σ fexp[ingpc no nulo]', 'Personas con ingpc', 'INEC ENEMDU'),
('GINI_INGRESO_PC', 'Coeficiente de Gini del ingreso per cápita', 'indice', '1 − Σ_i w_i (S_{i−1} + S_i) / (W · S_n), con personas ordenadas por ingpc, w = fexp, S = suma acumulada de w·ingpc', 'Personas con ingpc', 'INEC ENEMDU')
ON CONFLICT (codigo) DO NOTHING;

CREATE OR REPLACE VIEW hogares.vw_enemdu_persona_actividad AS
SELECT f.*, a.ciiu_codigo, a.seccion
FROM hogares.fact_enemdu_persona f
LEFT JOIN ref.dim_actividad a ON a.nivel = 4 AND substr(a.ciiu_codigo, 2) = f.clase_ciiu AND a.es_ciiu;
COMMENT ON VIEW hogares.vw_enemdu_persona_actividad IS 'Microdato de personas con la clase CIIU de p40 unida a ref.dim_actividad (código con sección y sección).';

CREATE OR REPLACE VIEW hogares.vw_indicador_vigente AS
SELECT p.encuesta, p.base, p.periodo, p.flag_quiebre, d.codigo AS dominio, i.codigo AS indicador,
       i.nombre, i.unidad, f.valor, f.n_muestral
FROM hogares.fact_indicador_periodo f
JOIN hogares.dim_periodo_encuesta p USING (periodo_encuesta_id)
JOIN hogares.dim_dominio_estadistico d USING (dominio_id)
JOIN hogares.dim_indicador i USING (indicador_id);
COMMENT ON VIEW hogares.vw_indicador_vigente IS 'Indicadores de la ENEMDU legibles (base, periodo, dominio, indicador, valor). Pensada para el consumo y para las vistas llm.*.';

INSERT INTO meta_hogares.regla_calidad (codigo, descripcion, tabla, severidad, consulta) VALUES
('ENE_K1', 'Toda persona de la ENEMDU tiene su hogar en la misma base', 'hogares.fact_enemdu_persona', 'ERROR',
 $q$SELECT p.periodo_encuesta_id, p.id_persona FROM hogares.fact_enemdu_persona p
    LEFT JOIN hogares.fact_enemdu_hogar h USING (periodo_encuesta_id, id_hogar)
    WHERE h.id_hogar IS NULL$q$),
('ENE_F2', 'La población expandida de la ENEMDU está a ±3% de la proyección del INEC para ese año', 'hogares.fact_indicador_periodo', 'WARN',
 $q$SELECT p.base, p.periodo, f.valor AS expandida, pr.poblacion
    FROM hogares.fact_indicador_periodo f
    JOIN hogares.dim_periodo_encuesta p USING (periodo_encuesta_id)
    JOIN hogares.dim_indicador i USING (indicador_id)
    JOIN hogares.dim_dominio_estadistico d USING (dominio_id)
    JOIN (SELECT fecha_id, sum(poblacion_n) poblacion FROM hogares.vw_poblacion_canton_anio GROUP BY 1) pr
      ON pr.fecha_id = p.fecha_id
    WHERE i.codigo = 'POBLACION_EXPANDIDA_N' AND d.codigo = 'NACIONAL'
      AND abs(f.valor / pr.poblacion - 1) > 0.03$q$),
('ENE_G1', 'Toda ubicación de la ENEMDU tiene al menos el cantón resuelto', 'hogares.dim_ubicacion_reportada', 'WARN',
 $q$SELECT * FROM hogares.dim_ubicacion_reportada WHERE fuente = 'inec_enemdu' AND canton_id IS NULL$q$)
ON CONFLICT (codigo) DO NOTHING;
