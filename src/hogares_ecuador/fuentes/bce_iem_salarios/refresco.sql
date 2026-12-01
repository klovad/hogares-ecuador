-- staging_hogares.salario_mes → hogares.fact_salario_mes (cada mes desde la edición más
-- reciente que lo contiene; el registro oficial del año se toma de cualquier edición que lo cite).
-- Separador entre sentencias: ";" seguido de una línea en blanco.

INSERT INTO hogares.fact_salario_mes AS f (fecha_id, sbu_usd, decimo_tercero_usd,
    decimo_cuarto_usd, componentes_proceso_usd, total_usd, en_proceso_unificacion,
    registro_oficial, edicion_iem, source_file)
SELECT to_char((make_date(s.anio, s.mes, 1) + interval '1 month - 1 day')::date, 'YYYYMMDD')::int,
       s.sbu_usd, s.decimo_tercero_usd, s.decimo_cuarto_usd, s.componentes_proceso_usd,
       s.total_usd, s.anio <= 2006,
       (SELECT r.registro_oficial FROM staging_hogares.salario_mes r
        WHERE r.anio = s.anio AND r.registro_oficial IS NOT NULL
        ORDER BY r.edicion_iem DESC LIMIT 1),
       s.edicion_iem, s.source_file
FROM (SELECT DISTINCT ON (anio, mes) * FROM staging_hogares.salario_mes
      ORDER BY anio, mes, edicion_iem DESC) s
ON CONFLICT (fecha_id) DO UPDATE
SET sbu_usd = EXCLUDED.sbu_usd, decimo_tercero_usd = EXCLUDED.decimo_tercero_usd,
    decimo_cuarto_usd = EXCLUDED.decimo_cuarto_usd,
    componentes_proceso_usd = EXCLUDED.componentes_proceso_usd, total_usd = EXCLUDED.total_usd,
    en_proceso_unificacion = EXCLUDED.en_proceso_unificacion,
    registro_oficial = EXCLUDED.registro_oficial, edicion_iem = EXCLUDED.edicion_iem,
    source_file = EXCLUDED.source_file
WHERE (f.sbu_usd, f.decimo_tercero_usd, f.decimo_cuarto_usd, f.componentes_proceso_usd,
       f.total_usd, f.registro_oficial, f.edicion_iem)
      IS DISTINCT FROM (EXCLUDED.sbu_usd, EXCLUDED.decimo_tercero_usd, EXCLUDED.decimo_cuarto_usd,
       EXCLUDED.componentes_proceso_usd, EXCLUDED.total_usd, EXCLUDED.registro_oficial,
       EXCLUDED.edicion_iem);
