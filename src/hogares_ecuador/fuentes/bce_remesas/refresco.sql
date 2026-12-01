-- staging_hogares.remesas_* → hogares.fact_remesas_mes, dim_entidad_remesa, fact_remesas_entidad_mes
-- Separador entre sentencias: ";" seguido de una línea en blanco.

INSERT INTO hogares.fact_remesas_mes AS f (fecha_id, ubicacion_id, codigo_pais, pais,
    tipo_transaccion, tipo_entidad, sector, monto_usd, giros_n, source_file)
SELECT to_char((make_date(s.anio, s.mes, 1) + interval '1 month - 1 day')::date, 'YYYYMMDD')::int,
       u.ubicacion_id, s.codigo_pais, s.pais, s.tipo_transaccion, s.tipo_entidad, s.sector,
       s.monto_usd, s.giros_n, s.source_file
FROM staging_hogares.remesas_ubicacion s
JOIN hogares.dim_ubicacion_reportada u
  ON u.fuente = 'bce_remesas' AND u.nivel = 'PARROQUIA'
 AND u.codigo_reportado = s.codigo_parroquia AND u.nombre_reportado = s.parroquia_nombre
ON CONFLICT (fecha_id, ubicacion_id, codigo_pais, tipo_transaccion, tipo_entidad, sector) DO UPDATE
SET pais = EXCLUDED.pais, monto_usd = EXCLUDED.monto_usd, giros_n = EXCLUDED.giros_n,
    source_file = EXCLUDED.source_file
WHERE (f.pais, f.monto_usd, f.giros_n) IS DISTINCT FROM (EXCLUDED.pais, EXCLUDED.monto_usd, EXCLUDED.giros_n);

INSERT INTO hogares.dim_entidad_remesa (tipo_entidad, entidad)
SELECT DISTINCT tipo_entidad, entidad FROM staging_hogares.remesas_entidad
ON CONFLICT (tipo_entidad, entidad) DO NOTHING;

INSERT INTO hogares.fact_remesas_entidad_mes AS f (fecha_id, tipo_transaccion,
    entidad_remesa_id, monto_usd, giros_n, source_file)
SELECT to_char((make_date(s.anio, s.mes, 1) + interval '1 month - 1 day')::date, 'YYYYMMDD')::int,
       s.tipo_transaccion, e.entidad_remesa_id, s.monto_usd, s.giros_n, s.source_file
FROM staging_hogares.remesas_entidad s
JOIN hogares.dim_entidad_remesa e USING (tipo_entidad, entidad)
ON CONFLICT (fecha_id, tipo_transaccion, entidad_remesa_id) DO UPDATE
SET monto_usd = EXCLUDED.monto_usd, giros_n = EXCLUDED.giros_n, source_file = EXCLUDED.source_file
WHERE (f.monto_usd, f.giros_n) IS DISTINCT FROM (EXCLUDED.monto_usd, EXCLUDED.giros_n);
