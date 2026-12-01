-- Contrato §4: COMMENT en toda columna de consumo. Faltaban las llaves subrogadas.
COMMENT ON COLUMN hogares.dim_ubicacion_reportada.ubicacion_id IS 'Llave subrogada de la ubicación reportada.';
COMMENT ON COLUMN hogares.dim_dominio_estadistico.dominio_id IS 'Llave subrogada del dominio estadístico.';
COMMENT ON COLUMN hogares.dim_categoria.categoria_id IS 'Llave subrogada de la categoría.';
COMMENT ON COLUMN hogares.dim_indicador.indicador_id IS 'Llave subrogada del indicador.';
COMMENT ON COLUMN hogares.dim_entidad_remesa.entidad_remesa_id IS 'Llave subrogada de la entidad de remesas.';
COMMENT ON COLUMN hogares.dim_beneficio.beneficio_id IS 'Llave subrogada del tipo de beneficio.';
COMMENT ON COLUMN hogares.dim_periodo_encuesta.periodo_encuesta_id IS 'Llave subrogada de la base y periodo de encuesta.';
COMMENT ON COLUMN hogares.dim_ccif.ccif_id IS 'Llave subrogada del código CCIF.';
COMMENT ON TABLE hogares.dim_ccif IS 'Árbol de la Clasificación del Consumo Individual por Finalidades (CCIF 2018) del IPC base jul 2025 – jun 2026: 13 divisiones, 43 grupos, 90 clases, 156 subclases, 348 productos, más el índice general (código 0). Los códigos CCIF 1999 de la base 2014 están en puente_ccif_1999_2018.';
COMMENT ON COLUMN hogares.dim_ccif.version_ccif IS 'CCIF2018.';
