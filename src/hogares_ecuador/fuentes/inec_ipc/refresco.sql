-- staging_hogares.ipc_* → hogares.fact_ipc_ponderacion, hogares.fact_ipc_indice_mes
-- (solo meses que existen en ref.dim_fecha, que desde 2026-12 empieza en 1927).
-- Separador entre sentencias: ";" seguido de una línea en blanco.

INSERT INTO hogares.fact_ipc_ponderacion AS f (base_ipc, dominio_id, ccif_id, ponderacion, source_file)
SELECT s.base_ipc, d.dominio_id, c.ccif_id, s.ponderacion, s.source_file
FROM staging_hogares.ipc_ponderacion s
JOIN hogares.dim_dominio_estadistico d ON d.fuente = 'inec_ipc' AND d.codigo = s.dominio
JOIN hogares.dim_ccif c ON c.version_ccif = 'CCIF2018' AND c.codigo = s.codigo_ccif
ON CONFLICT (base_ipc, dominio_id, ccif_id) DO UPDATE
SET ponderacion = EXCLUDED.ponderacion, source_file = EXCLUDED.source_file
WHERE f.ponderacion IS DISTINCT FROM EXCLUDED.ponderacion;

INSERT INTO hogares.fact_ipc_indice_mes AS f (fecha_id, dominio_id, ccif_id, serie, base_ipc,
    indice, source_file)
SELECT fe.fecha_id, d.dominio_id, c.ccif_id, s.serie, 'jul2025-jun2026=100', s.indice, s.source_file
FROM staging_hogares.ipc_indice s
JOIN ref.dim_fecha fe ON fe.fecha = (make_date(s.anio, s.mes, 1) + interval '1 month - 1 day')::date
JOIN hogares.dim_dominio_estadistico d ON d.fuente = 'inec_ipc' AND d.codigo = s.dominio
JOIN hogares.dim_ccif c ON c.version_ccif = 'CCIF2018' AND c.codigo = s.codigo_ccif
ON CONFLICT (fecha_id, dominio_id, ccif_id, serie) DO UPDATE
SET indice = EXCLUDED.indice, source_file = EXCLUDED.source_file
WHERE f.indice IS DISTINCT FROM EXCLUDED.indice;
