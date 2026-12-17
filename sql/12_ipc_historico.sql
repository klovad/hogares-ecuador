-- ref.dim_fecha empieza ahora en 1927: el índice general histórico (DECON_01, desde 1969)
-- llega completo al hecho. Solo cambia la documentación; los datos los trae el refresco del IPC.

COMMENT ON TABLE hogares.fact_ipc_indice_mes IS 'Índice de Precios al Consumidor por mes, dominio y código CCIF. Fuente: INEC (G13: único IPC del ecosistema). Base julio 2025 – junio 2026 = 100. serie: MENSUAL = tabulado vigente, detalle hasta producto desde jul-2026; EMPALMADA = series empalmadas ene-2005 – jun-2026, hasta clase; GENERAL_HISTORICA = índice general nacional desde enero de 1969.';
