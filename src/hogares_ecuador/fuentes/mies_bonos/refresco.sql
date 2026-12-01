-- staging_hogares.transferencia_mes → hogares.dim_beneficio, hogares.fact_transferencia_mes
-- Separador entre sentencias: ";" seguido de una línea en blanco.

INSERT INTO hogares.dim_beneficio (tipo_beneficio)
SELECT DISTINCT tipo_beneficio FROM staging_hogares.transferencia_mes
ON CONFLICT (tipo_beneficio) DO NOTHING;

INSERT INTO hogares.fact_transferencia_mes AS f (fecha_id, ubicacion_id, beneficio_id,
    zona_planificacion, distrito_mies, area, edad, sexo, tipo_discapacidad,
    porcentaje_discapacidad, etnia, beneficiarios_n, source_file)
SELECT to_char((make_date(s.anio, s.mes, 1) + interval '1 month - 1 day')::date, 'YYYYMMDD')::int,
       u.ubicacion_id, b.beneficio_id, s.zona_planificacion, s.distrito_mies, s.area, s.edad,
       s.sexo, s.tipo_discapacidad, s.porcentaje_discapacidad, s.etnia, s.beneficiarios_n,
       s.source_file
FROM staging_hogares.transferencia_mes s
JOIN hogares.dim_beneficio b USING (tipo_beneficio)
JOIN hogares.dim_ubicacion_reportada u
  ON u.fuente = 'mies_bonos' AND u.nivel = 'PARROQUIA'
 AND u.codigo_reportado = s.codigo_parroquia AND u.nombre_reportado = s.parroquia_nombre
ON CONFLICT (fecha_id, ubicacion_id, beneficio_id, zona_planificacion, distrito_mies, area,
             edad, sexo, tipo_discapacidad, porcentaje_discapacidad, etnia) DO UPDATE
SET beneficiarios_n = EXCLUDED.beneficiarios_n, source_file = EXCLUDED.source_file
WHERE f.beneficiarios_n IS DISTINCT FROM EXCLUDED.beneficiarios_n;
