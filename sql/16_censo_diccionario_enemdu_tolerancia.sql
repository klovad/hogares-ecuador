-- 1. ENE_F2: la ENEMDU se expande con una proyección anterior al Censo 2022, distinta de la que
--    carga este repo (revisión 2024). La diferencia es de 4 a 5% y no es un error de carga
--    (docs/fuentes/inec_enemdu.md). La regla queda para avisar si se aleja más.
-- 2. Censo 2022: el diccionario oficial del INEC se carga en dim_categoria (fuente inec_censo).

UPDATE meta_hogares.regla_calidad
SET descripcion = 'La población expandida de la ENEMDU está a ±6% de la proyección del INEC para ese año. No son la misma proyección: la encuesta usa una anterior al Censo 2022',
    consulta = replace(consulta, '> 0.03', '> 0.06')
WHERE codigo = 'ENE_F2';

COMMENT ON COLUMN hogares.fact_enemdu_persona.fexp IS 'Factor de expansión de la persona en esa base. Suma más población que vw_poblacion_canton_anio (4 a 5% en 2025) porque el INEC lo calibra con una proyección anterior al Censo 2022: las tasas se calculan dentro de la encuesta, sin dividir para esa vista.';
COMMENT ON COLUMN hogares.fact_enemdu_hogar.fexp IS 'Factor de expansión del hogar. Calibrado con una proyección de población anterior al Censo 2022 (ver fact_enemdu_persona.fexp).';

INSERT INTO meta_hogares.regla_calidad (codigo, descripcion, tabla, severidad, consulta) VALUES
('CEN_D1', 'Todo código categórico del censo existe en dim_categoria', 'hogares.fact_censo_canton_variable', 'WARN',
 $q$SELECT f.variable, f.codigo, sum(f.casos_n) AS casos
    FROM hogares.fact_censo_canton_variable f
    LEFT JOIN hogares.dim_categoria c ON c.fuente = 'inec_censo' AND c.variable = f.variable AND c.codigo = f.codigo
    WHERE f.variable NOT IN ('_TOTAL', 'P03', 'M03', 'E01') AND f.codigo <> '' AND c.categoria_id IS NULL
    GROUP BY f.variable, f.codigo$q$)
ON CONFLICT (codigo) DO NOTHING;

COMMENT ON COLUMN hogares.fact_censo_canton_variable.variable IS 'Nombre literal de la variable del censo (p. ej. NBI, CONDACT, DEF_HAB) o _TOTAL. Sus categorías están en dim_categoria (fuente inec_censo).';
COMMENT ON COLUMN hogares.fact_censo_canton_variable.codigo IS 'Código literal. Su descripción está en dim_categoria (fuente inec_censo); vacío cuando la fuente lo deja en blanco, que el diccionario no explica. En P03 y M03 es la edad y en E01 el año: dim_categoria solo describe sus códigos especiales.';
