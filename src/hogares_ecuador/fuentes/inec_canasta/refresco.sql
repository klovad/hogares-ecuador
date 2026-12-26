-- staging_hogares.canasta_mes → hogares.fact_canasta_mes (serie nacional desde nov-1982, en
-- dólares corrientes según el INEC; ver docs/fuentes/inec_canasta.md).
-- Separador entre sentencias: ";" seguido de una línea en blanco.

INSERT INTO hogares.fact_canasta_mes AS f (fecha_id, dominio_id, nivel, codigo_rubro,
    descripcion, version_canasta, costo_usd, source_file)
SELECT fe.fecha_id, d.dominio_id, s.nivel, s.codigo_rubro, s.descripcion, s.version_canasta,
       s.costo_usd, s.source_file
FROM staging_hogares.canasta_mes s
JOIN ref.dim_fecha fe
  ON fe.fecha = (make_date(s.anio, s.mes, 1) + interval '1 month - 1 day')::date
JOIN hogares.dim_dominio_estadistico d ON d.fuente = 'inec_canasta' AND d.codigo = s.dominio
ON CONFLICT (fecha_id, dominio_id, nivel, codigo_rubro, version_canasta) DO UPDATE
SET descripcion = EXCLUDED.descripcion, costo_usd = EXCLUDED.costo_usd,
    source_file = EXCLUDED.source_file
WHERE (f.descripcion, f.costo_usd) IS DISTINCT FROM (EXCLUDED.descripcion, EXCLUDED.costo_usd);
