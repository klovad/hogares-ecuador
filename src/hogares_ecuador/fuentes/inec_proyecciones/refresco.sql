-- staging_hogares.poblacion_proyeccion → hogares.fact_poblacion_anual
-- Separador entre sentencias: ";" seguido de una línea en blanco.

INSERT INTO hogares.fact_poblacion_anual AS f (ubicacion_id, fecha_id, area, sexo, edad,
    edad_simple, revision, tipo_cifra, poblacion_n, source_file)
SELECT u.ubicacion_id, s.anio * 10000 + 1231, s.area, s.sexo, s.edad,
       CASE WHEN s.edad LIKE '100%' THEN 100 ELSE s.edad::int END,
       s.revision, s.tipo_cifra, s.poblacion_n, s.source_file
FROM staging_hogares.poblacion_proyeccion s
JOIN hogares.dim_ubicacion_reportada u
  ON u.fuente = 'inec_proyecciones' AND u.nivel = 'CANTON'
 AND u.codigo_reportado = s.codigo_canton AND u.nombre_reportado = s.canton_nombre
ON CONFLICT (ubicacion_id, fecha_id, area, sexo, edad, revision) DO UPDATE
SET tipo_cifra = EXCLUDED.tipo_cifra, poblacion_n = EXCLUDED.poblacion_n,
    source_file = EXCLUDED.source_file
WHERE (f.tipo_cifra, f.poblacion_n) IS DISTINCT FROM (EXCLUDED.tipo_cifra, EXCLUDED.poblacion_n);
