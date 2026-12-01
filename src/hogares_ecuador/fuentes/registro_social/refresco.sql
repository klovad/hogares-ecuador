-- staging_hogares.registro_social_hogar → hogares.fact_registro_social_corte
-- Separador entre sentencias: ";" seguido de una línea en blanco.

INSERT INTO hogares.fact_registro_social_corte AS f (fecha_id, ubicacion_id, s1_id03, s3_vi02,
    s3_vi05_est, s3_vi04_est, s3_vi03_est, s3_vi05, s3_vi04, s3_vi03, s3_vi01, s4_ho08,
    s4_ho17, s4_ho16, s4_ho06, s4_ho01, s4_ho19, s4_ho12, s4_ho21, s4_ho22, decil,
    tipo_pobreza, hogares_n, nucleos_n, personas_n, source_file)
SELECT to_char(s.fecha_corte, 'YYYYMMDD')::int, u.ubicacion_id, s.s1_id03, s.s3_vi02,
       s.s3_vi05_est, s.s3_vi04_est, s.s3_vi03_est, s.s3_vi05, s.s3_vi04, s.s3_vi03, s.s3_vi01,
       s.s4_ho08, s.s4_ho17, s.s4_ho16, s.s4_ho06, s.s4_ho01, s.s4_ho19, s.s4_ho12, s.s4_ho21,
       s.s4_ho22, s.decil::smallint, s.tipo_pob_irs25, s.hogares_n, s.nucleos_n, s.personas_n,
       s.source_file
FROM staging_hogares.registro_social_hogar s
JOIN hogares.dim_ubicacion_reportada u
  ON u.fuente = 'registro_social' AND u.nivel = 'PARROQUIA'
 AND u.codigo_reportado = s.codigo_parroquia AND u.nombre_reportado = s.parroquia_nombre
ON CONFLICT (fecha_id, ubicacion_id, s1_id03, s3_vi02, s3_vi05_est, s3_vi04_est, s3_vi03_est,
             s3_vi05, s3_vi04, s3_vi03, s3_vi01, s4_ho08, s4_ho17, s4_ho16, s4_ho06, s4_ho01,
             s4_ho19, s4_ho12, s4_ho21, s4_ho22, decil, tipo_pobreza) DO UPDATE
SET hogares_n = EXCLUDED.hogares_n, nucleos_n = EXCLUDED.nucleos_n,
    personas_n = EXCLUDED.personas_n, source_file = EXCLUDED.source_file
WHERE (f.hogares_n, f.nucleos_n, f.personas_n)
      IS DISTINCT FROM (EXCLUDED.hogares_n, EXCLUDED.nucleos_n, EXCLUDED.personas_n);
