-- staging_hogares.enemdu_* → hogares.fact_enemdu_persona, fact_enemdu_hogar y
-- fact_indicador_periodo (decisión H3: fórmulas de dim_indicador).
-- dim_periodo_encuesta la registra el loader antes de este refresco.
-- Separador entre sentencias: ";" seguido de una línea en blanco.

INSERT INTO hogares.fact_enemdu_hogar AS f (periodo_encuesta_id, id_hogar, id_vivienda,
    periodo_mes, ubicacion_id, area, fexp, variables, source_file)
SELECT p.periodo_encuesta_id, s.id_hogar, s.id_vivienda, s.periodo_mes, u.ubicacion_id, s.area,
       s.fexp, s.variables, s.source_file
FROM staging_hogares.enemdu_hogar s
JOIN hogares.dim_periodo_encuesta p ON p.encuesta = 'ENEMDU' AND p.base = s.base AND p.periodo = s.periodo
JOIN hogares.dim_ubicacion_reportada u
  ON u.fuente = 'inec_enemdu' AND u.nivel = 'PARROQUIA' AND u.codigo_reportado = s.codigo_parroquia
 AND u.nombre_reportado = ''
ON CONFLICT (periodo_encuesta_id, id_hogar) DO UPDATE
SET id_vivienda = EXCLUDED.id_vivienda, periodo_mes = EXCLUDED.periodo_mes,
    ubicacion_id = EXCLUDED.ubicacion_id, area = EXCLUDED.area, fexp = EXCLUDED.fexp,
    variables = EXCLUDED.variables, source_file = EXCLUDED.source_file
WHERE (f.fexp, f.variables, f.ubicacion_id) IS DISTINCT FROM (EXCLUDED.fexp, EXCLUDED.variables, EXCLUDED.ubicacion_id);

INSERT INTO hogares.fact_enemdu_persona AS f (periodo_encuesta_id, id_persona, id_hogar,
    periodo_mes, ubicacion_id, area, estrato, upm, sexo, edad, nivel_instruccion, condact,
    empleo, desempleo, secemp, rama1, grupo1, clase_ciiu, ingreso_laboral_usd,
    ingreso_laboral_no_informa, ingreso_per_capita_usd, pobreza, pobreza_extrema, fexp, source_file)
SELECT p.periodo_encuesta_id, s.id_persona, s.id_hogar, s.periodo_mes, u.ubicacion_id, s.area,
       s.estrato, s.upm, s.sexo, s.edad, s.nivel_instruccion, s.condact, s.empleo, s.desempleo,
       s.secemp, s.rama1, s.grupo1, s.clase_ciiu, s.ingreso_laboral_usd,
       s.ingreso_laboral_no_informa, s.ingreso_per_capita_usd, s.pobreza, s.pobreza_extrema,
       s.fexp, s.source_file
FROM staging_hogares.enemdu_persona s
JOIN hogares.dim_periodo_encuesta p ON p.encuesta = 'ENEMDU' AND p.base = s.base AND p.periodo = s.periodo
JOIN hogares.dim_ubicacion_reportada u
  ON u.fuente = 'inec_enemdu' AND u.nivel = 'PARROQUIA' AND u.codigo_reportado = s.codigo_parroquia
 AND u.nombre_reportado = ''
ON CONFLICT (periodo_encuesta_id, id_persona) DO UPDATE
SET fexp = EXCLUDED.fexp, pobreza = EXCLUDED.pobreza, pobreza_extrema = EXCLUDED.pobreza_extrema,
    ingreso_per_capita_usd = EXCLUDED.ingreso_per_capita_usd,
    ingreso_laboral_usd = EXCLUDED.ingreso_laboral_usd, condact = EXCLUDED.condact,
    ubicacion_id = EXCLUDED.ubicacion_id, source_file = EXCLUDED.source_file
WHERE (f.fexp, f.pobreza, f.pobreza_extrema, f.ingreso_per_capita_usd, f.ingreso_laboral_usd, f.condact)
      IS DISTINCT FROM (EXCLUDED.fexp, EXCLUDED.pobreza, EXCLUDED.pobreza_extrema,
      EXCLUDED.ingreso_per_capita_usd, EXCLUDED.ingreso_laboral_usd, EXCLUDED.condact);

DELETE FROM hogares.fact_indicador_periodo
WHERE periodo_encuesta_id IN (SELECT DISTINCT periodo_encuesta_id FROM hogares.fact_enemdu_persona);

INSERT INTO hogares.fact_indicador_periodo (periodo_encuesta_id, dominio_id, indicador_id, valor, n_muestral)
WITH base AS (
    SELECT f.periodo_encuesta_id, d.dominio_id, f.id_persona, f.fexp, f.pobreza, f.pobreza_extrema,
           f.condact, f.empleo, f.desempleo, f.ingreso_per_capita_usd AS ingpc
    FROM hogares.fact_enemdu_persona f
    JOIN hogares.dim_dominio_estadistico d ON d.fuente = 'inec_enemdu'
     AND (d.codigo = 'NACIONAL' OR (d.codigo = 'URBANO' AND f.area = 1) OR (d.codigo = 'RURAL' AND f.area = 2))
),
agg AS (
    SELECT periodo_encuesta_id, dominio_id,
           sum(fexp) AS pob, count(*) AS n,
           100 * sum(fexp) FILTER (WHERE pobreza = 1) / nullif(sum(fexp) FILTER (WHERE pobreza IS NOT NULL), 0) AS pobreza,
           count(*) FILTER (WHERE pobreza IS NOT NULL) AS n_pobreza,
           100 * sum(fexp) FILTER (WHERE pobreza_extrema = 1) / nullif(sum(fexp) FILTER (WHERE pobreza_extrema IS NOT NULL), 0) AS extrema,
           count(*) FILTER (WHERE pobreza_extrema IS NOT NULL) AS n_extrema,
           100 * sum(fexp) FILTER (WHERE empleo OR desempleo) / nullif(sum(fexp) FILTER (WHERE condact <> 0), 0) AS participacion,
           count(*) FILTER (WHERE condact <> 0) AS n_pet,
           100 * sum(fexp) FILTER (WHERE desempleo) / nullif(sum(fexp) FILTER (WHERE empleo OR desempleo), 0) AS desempleo,
           100 * sum(fexp) FILTER (WHERE condact = 1) / nullif(sum(fexp) FILTER (WHERE empleo OR desempleo), 0) AS adecuado,
           count(*) FILTER (WHERE empleo OR desempleo) AS n_pea,
           sum(fexp * ingpc) / nullif(sum(fexp) FILTER (WHERE ingpc IS NOT NULL), 0) AS ingpc,
           count(*) FILTER (WHERE ingpc IS NOT NULL) AS n_ingpc
    FROM base GROUP BY 1, 2
),
acum AS (
    SELECT periodo_encuesta_id, dominio_id, fexp, ingpc,
           sum(fexp * ingpc) OVER (PARTITION BY periodo_encuesta_id, dominio_id
                                   ORDER BY ingpc, id_persona ROWS UNBOUNDED PRECEDING) AS s
    FROM base WHERE ingpc IS NOT NULL
),
gini AS (
    SELECT periodo_encuesta_id, dominio_id,
           1 - sum(fexp * (2 * s - fexp * ingpc)) / (sum(fexp) * sum(fexp * ingpc)) AS gini
    FROM acum GROUP BY 1, 2
)
SELECT a.periodo_encuesta_id, a.dominio_id, i.indicador_id, v.valor, v.n
FROM agg a
JOIN gini g USING (periodo_encuesta_id, dominio_id)
CROSS JOIN LATERAL (VALUES
    ('POBLACION_EXPANDIDA_N', a.pob, a.n),
    ('POBREZA_PCT', a.pobreza, a.n_pobreza),
    ('POBREZA_EXTREMA_PCT', a.extrema, a.n_extrema),
    ('TASA_PARTICIPACION_PCT', a.participacion, a.n_pet),
    ('DESEMPLEO_PCT', a.desempleo, a.n_pea),
    ('EMPLEO_ADECUADO_PCT', a.adecuado, a.n_pea),
    ('INGRESO_PC_PROMEDIO_USD', a.ingpc, a.n_ingpc),
    ('GINI_INGRESO_PC', g.gini, a.n_ingpc)
) AS v(codigo, valor, n)
JOIN hogares.dim_indicador i ON i.codigo = v.codigo
WHERE v.valor IS NOT NULL;
