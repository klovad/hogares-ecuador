-- Vistas del censo 2022 por cantón (docs/fuentes/inec_censo_2022.md): pobreza por NBI, déficit
-- habitacional, analfabetismo y emigrantes por país de destino.
--
-- El analfabetismo oficial es de 15 años o más y ANALF se calcula desde los 5, así que hace
-- falta el cruce con el grupo de edad. En una base que ya tenía el censo cargado, llenar la
-- tabla nueva después de migrar:
--   uv run hogares-ecuador actualizar --fuentes inec_censo --sin-descarga --reprocesar

CREATE TABLE IF NOT EXISTS hogares.fact_censo_canton_analfabetismo (
    ubicacion_id  INT NOT NULL REFERENCES hogares.dim_ubicacion_reportada,
    censo         SMALLINT NOT NULL,
    area          TEXT NOT NULL,
    gedad         TEXT NOT NULL,
    analf         TEXT NOT NULL,
    casos_n       BIGINT NOT NULL CHECK (casos_n > 0),
    source_file   TEXT NOT NULL,
    fecha_carga   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (ubicacion_id, censo, area, gedad, analf)
);
COMMENT ON TABLE hogares.fact_censo_canton_analfabetismo IS 'Personas del censo por cantón, área, grupo de edad y condición de analfabetismo, con los códigos literales del INEC. Existe porque la tasa oficial es de 15 años o más y fact_censo_canton_variable no cruza variables. Fuente: BDD_CPV2022_CANT_CSV.zip.';
COMMENT ON COLUMN hogares.fact_censo_canton_analfabetismo.ubicacion_id IS 'Cantón (columna CANTON del censo).';
COMMENT ON COLUMN hogares.fact_censo_canton_analfabetismo.censo IS 'Año del censo (2022).';
COMMENT ON COLUMN hogares.fact_censo_canton_analfabetismo.area IS 'Columna AUR literal: 1 área urbana, 2 área rural.';
COMMENT ON COLUMN hogares.fact_censo_canton_analfabetismo.gedad IS 'Código literal de GEDAD (grupos de edad; 5 = de 15 a 19 años). Descripción en dim_categoria.';
COMMENT ON COLUMN hogares.fact_censo_canton_analfabetismo.analf IS 'Código literal de ANALF: 1 analfabeto, 2 alfabeto; vacío en menores de 5 años.';
COMMENT ON COLUMN hogares.fact_censo_canton_analfabetismo.casos_n IS 'Número de personas.';
COMMENT ON COLUMN hogares.fact_censo_canton_analfabetismo.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_censo_canton_analfabetismo.fecha_carga IS 'Momento de la carga.';

-- País de destino de los emigrantes (E04): seis dígitos; los tres últimos son el código
-- numérico de Naciones Unidas, según el anexo de clasificadores del censo.
ALTER TABLE hogares.dim_pais_reportado
    ALTER COLUMN codigo_reportado TYPE VARCHAR(6),
    DROP CONSTRAINT dim_pais_reportado_estado_resolucion_check;
ALTER TABLE hogares.dim_pais_reportado
    ADD CONSTRAINT dim_pais_reportado_estado_resolucion_check CHECK (estado_resolucion IN (
        'RESUELTA', 'RESUELTA_POR_ALIAS', 'PAIS_SIN_CODIGO_ISO', 'AGREGADO_NO_PAIS', 'NO_RESUELTA'));

COMMENT ON TABLE hogares.dim_pais_reportado IS 'País tal como lo publica cada fuente (código y nombre literales) y su resolución contra ref.dim_pais por código numérico, directo o por ref.alias_codigo_pais. Patrón G12: la llave del hecho nunca es NULL aunque el país no esté en ref.';
COMMENT ON COLUMN hogares.dim_pais_reportado.codigo_reportado IS 'Código literal de la fuente. bce_remesas: ISO 3166-1 numérico, 3 dígitos (840 = Estados Unidos). inec_censo: 6 dígitos; los 3 últimos son el código numérico de Naciones Unidas (882724 = España).';
COMMENT ON COLUMN hogares.dim_pais_reportado.pais_id IS 'País en ref.dim_pais: por codigo_numerico o, si no aparece, por ref.alias_codigo_pais. NULL en PAIS_SIN_CODIGO_ISO, AGREGADO_NO_PAIS y NO_RESUELTA.';
COMMENT ON COLUMN hogares.dim_pais_reportado.estado_resolucion IS 'RESUELTA (código vigente en ref.dim_pais), RESUELTA_POR_ALIAS (código que ISO cambió, en ref.alias_codigo_pais; p. ej. 736 SUDÁN → 729), PAIS_SIN_CODIGO_ISO (país sin código numérico ISO, que ref no admite; p. ej. 689 KOSOVO), AGREGADO_NO_PAIS (grupo o territorio que hoy no es un solo país; p. ej. OTRAS NACIONES DE EUROPA o SERBIA Y MONTENEGRO) o NO_RESUELTA (ref no tiene el código, o la fuente ignora el país). No se infiere el país.';

CREATE OR REPLACE VIEW hogares.vw_censo_nbi_canton AS
SELECT u.canton_id, f.censo,
       coalesce(sum(f.casos_n) FILTER (WHERE f.codigo = '1'), 0) AS pobres_n,
       sum(f.casos_n) AS personas_n,
       round(100.0 * coalesce(sum(f.casos_n) FILTER (WHERE f.codigo = '1'), 0) / sum(f.casos_n), 2) AS pobres_pct
FROM hogares.fact_censo_canton_variable f
JOIN hogares.dim_ubicacion_reportada u USING (ubicacion_id)
WHERE f.unidad = 'PERSONA' AND f.variable = 'NBI' AND f.codigo <> ''
GROUP BY u.canton_id, f.censo;
COMMENT ON VIEW hogares.vw_censo_nbi_canton IS 'Pobreza por necesidades básicas insatisfechas (NBI) por cantón, en personas. personas_n es el denominador: personas con NBI calculado, sin las que el censo deja en blanco. Una tasa nacional o provincial se calcula sumando pobres_n y personas_n, no promediando pobres_pct.';

CREATE OR REPLACE VIEW hogares.vw_censo_deficit_habitacional_canton AS
SELECT u.canton_id, f.censo,
       coalesce(sum(f.casos_n) FILTER (WHERE f.codigo = '2'), 0) AS cualitativo_n,
       coalesce(sum(f.casos_n) FILTER (WHERE f.codigo = '3'), 0) AS cuantitativo_n,
       coalesce(sum(f.casos_n) FILTER (WHERE f.codigo IN ('2', '3')), 0) AS deficit_n,
       sum(f.casos_n) AS viviendas_n,
       round(100.0 * coalesce(sum(f.casos_n) FILTER (WHERE f.codigo = '2'), 0) / sum(f.casos_n), 2) AS cualitativo_pct,
       round(100.0 * coalesce(sum(f.casos_n) FILTER (WHERE f.codigo = '3'), 0) / sum(f.casos_n), 2) AS cuantitativo_pct,
       round(100.0 * coalesce(sum(f.casos_n) FILTER (WHERE f.codigo IN ('2', '3')), 0) / sum(f.casos_n), 2) AS deficit_pct
FROM hogares.fact_censo_canton_variable f
JOIN hogares.dim_ubicacion_reportada u USING (ubicacion_id)
WHERE f.unidad = 'VIVIENDA' AND f.variable = 'DEF_HAB' AND f.codigo <> ''
GROUP BY u.canton_id, f.censo;
COMMENT ON VIEW hogares.vw_censo_deficit_habitacional_canton IS 'Déficit habitacional por cantón, en viviendas. Cualitativo: se puede recuperar con mejoras. Cuantitativo: hay que reemplazarla. viviendas_n es el denominador: viviendas particulares ocupadas. El estado de techo, paredes y piso es la opinión del informante. Las tasas de un grupo de cantones se calculan sumando los conteos.';

CREATE OR REPLACE VIEW hogares.vw_censo_analfabetismo_canton AS
SELECT u.canton_id, f.censo,
       coalesce(sum(f.casos_n) FILTER (WHERE f.analf = '1'), 0) AS analfabetas_n,
       sum(f.casos_n) AS personas_15_mas_n,
       round(100.0 * coalesce(sum(f.casos_n) FILTER (WHERE f.analf = '1'), 0) / sum(f.casos_n), 2) AS analfabetas_pct
FROM hogares.fact_censo_canton_analfabetismo f
JOIN hogares.dim_ubicacion_reportada u USING (ubicacion_id)
WHERE f.gedad::int >= 5 AND f.analf <> ''
GROUP BY u.canton_id, f.censo;
COMMENT ON VIEW hogares.vw_censo_analfabetismo_canton IS 'Analfabetismo por cantón en personas de 15 años o más (GEDAD 5 en adelante), como lo publica el INEC. personas_15_mas_n es el denominador. Las tasas de un grupo de cantones se calculan sumando los conteos.';

CREATE OR REPLACE VIEW hogares.vw_censo_emigrantes_canton_pais AS
SELECT u.canton_id, f.censo, f.codigo AS codigo_reportado, d.pais_id, p.alfa3,
       coalesce(p.nombre, d.nombre_reportado) AS pais,
       coalesce(d.estado_resolucion, 'NO_RESUELTA') AS estado_resolucion,
       sum(f.casos_n) AS emigrantes_n
FROM hogares.fact_censo_canton_variable f
JOIN hogares.dim_ubicacion_reportada u USING (ubicacion_id)
LEFT JOIN hogares.dim_pais_reportado d ON d.fuente = 'inec_censo' AND d.codigo_reportado = f.codigo
LEFT JOIN ref.dim_pais p ON p.pais_id = d.pais_id
WHERE f.unidad = 'EMIGRANTE' AND f.variable = 'E04'
GROUP BY u.canton_id, f.censo, f.codigo, d.pais_id, p.alfa3, coalesce(p.nombre, d.nombre_reportado),
         coalesce(d.estado_resolucion, 'NO_RESUELTA');
COMMENT ON VIEW hogares.vw_censo_emigrantes_canton_pais IS 'Emigrantes declarados en el censo por cantón de origen y país de destino (E04). Lo que no enlaza con un país de ref.dim_pais sale con su nombre literal y su estado_resolucion, para que los totales cuadren.';

INSERT INTO meta_hogares.regla_calidad (codigo, descripcion, tabla, severidad, consulta) VALUES
('CEN_J2', 'El cruce de analfabetismo por edad suma lo mismo que ANALF en fact_censo_canton_variable', 'hogares.fact_censo_canton_analfabetismo', 'ERROR',
 $q$SELECT * FROM (SELECT ubicacion_id, censo, area, codigo, casos_n FROM hogares.fact_censo_canton_variable
                   WHERE unidad = 'PERSONA' AND variable = 'ANALF') v
    FULL JOIN (SELECT ubicacion_id, censo, area, analf AS codigo, sum(casos_n) AS cruce_n
               FROM hogares.fact_censo_canton_analfabetismo GROUP BY 1, 2, 3, 4) c
      USING (ubicacion_id, censo, area, codigo)
    WHERE v.casos_n IS DISTINCT FROM c.cruce_n$q$),
('CEN_C1', 'Los totales nacionales del censo 2022 coinciden con los publicados: NBI, déficit habitacional y analfabetismo', 'hogares.fact_censo_canton_variable', 'ERROR',
 $q$SELECT * FROM (
      SELECT 'NBI' AS indicador, sum(pobres_n) AS cargado, 6713750 AS publicado FROM hogares.vw_censo_nbi_canton WHERE censo = 2022
      UNION ALL SELECT 'DEF_HAB', sum(deficit_n), 2338493 FROM hogares.vw_censo_deficit_habitacional_canton WHERE censo = 2022
      UNION ALL SELECT 'ANALF', sum(analfabetas_n), 472228 FROM hogares.vw_censo_analfabetismo_canton WHERE censo = 2022) x
    WHERE cargado <> publicado$q$),
('CEN_P1', 'Todo país de destino del censo está resuelto, salvo 999999 (se ignora) y 883274 (Franja de Gaza)', 'hogares.dim_pais_reportado', 'WARN',
 $q$SELECT codigo_reportado, pais, sum(emigrantes_n) AS emigrantes FROM hogares.vw_censo_emigrantes_canton_pais
    WHERE estado_resolucion = 'NO_RESUELTA' AND codigo_reportado NOT IN ('999999', '883274')
    GROUP BY codigo_reportado, pais$q$)
ON CONFLICT (codigo) DO NOTHING;
