-- staging_hogares.remesas_* → hogares.fact_remesas_mes, dim_entidad_remesa, fact_remesas_entidad_mes
-- Separador entre sentencias: ";" seguido de una línea en blanco.

-- País reportado, resuelto por código ISO numérico (sql/13 y sql/14): primero
-- ref.dim_pais.codigo_numerico y, si no aparece, ref.alias_codigo_pais. Si ref incorpora
-- después un código que estaba NO_RESUELTA, se resuelve aquí en la siguiente carga.
-- Países sin código numérico ISO (ref no los admite, E12 de empresas-ecuador): 689 KOSOVO.
INSERT INTO hogares.dim_pais_reportado AS d (fuente, codigo_reportado, nombre_reportado,
    pais_id, estado_resolucion)
SELECT DISTINCT ON (s.codigo_pais) 'bce_remesas', s.codigo_pais, s.pais,
       coalesce(p.pais_id, a.pais_id),
       CASE WHEN p.pais_id IS NOT NULL THEN 'RESUELTA'
            WHEN a.pais_id IS NOT NULL THEN 'RESUELTA_POR_ALIAS'
            WHEN s.codigo_pais IN ('689') THEN 'PAIS_SIN_CODIGO_ISO'
            ELSE 'NO_RESUELTA' END
FROM staging_hogares.remesas_ubicacion s
LEFT JOIN ref.dim_pais p ON p.codigo_numerico = s.codigo_pais
LEFT JOIN ref.alias_codigo_pais a ON a.codigo_numerico = s.codigo_pais
ORDER BY s.codigo_pais, s.anio DESC, s.mes DESC
ON CONFLICT (fuente, codigo_reportado) DO UPDATE
SET nombre_reportado = EXCLUDED.nombre_reportado, pais_id = EXCLUDED.pais_id,
    estado_resolucion = EXCLUDED.estado_resolucion
WHERE (d.nombre_reportado, d.pais_id, d.estado_resolucion)
      IS DISTINCT FROM (EXCLUDED.nombre_reportado, EXCLUDED.pais_id, EXCLUDED.estado_resolucion);

INSERT INTO hogares.fact_remesas_mes AS f (fecha_id, ubicacion_id, codigo_pais, pais,
    pais_reportado_id, tipo_transaccion, tipo_entidad, sector, monto_usd, giros_n, source_file)
SELECT to_char((make_date(s.anio, s.mes, 1) + interval '1 month - 1 day')::date, 'YYYYMMDD')::int,
       u.ubicacion_id, s.codigo_pais, s.pais, d.pais_reportado_id, s.tipo_transaccion,
       s.tipo_entidad, s.sector, s.monto_usd, s.giros_n, s.source_file
FROM staging_hogares.remesas_ubicacion s
JOIN hogares.dim_ubicacion_reportada u
  ON u.fuente = 'bce_remesas' AND u.nivel = 'PARROQUIA'
 AND u.codigo_reportado = s.codigo_parroquia AND u.nombre_reportado = s.parroquia_nombre
JOIN hogares.dim_pais_reportado d
  ON d.fuente = 'bce_remesas' AND d.codigo_reportado = s.codigo_pais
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
