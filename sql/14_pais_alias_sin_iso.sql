-- Resolución de país en dos pasos (empresas-ecuador, E12): primero ref.dim_pais.codigo_numerico
-- y, si no aparece, ref.alias_codigo_pais (códigos numéricos que ISO cambió, p. ej. 736 →
-- Sudán, hoy 729). Un país que ISO no codifica (689 KOSOVO) no entra en ref: queda con el
-- estado explícito PAIS_SIN_CODIGO_ISO para distinguirlo de un código pendiente. La lista de
-- esos códigos vive en fuentes/bce_remesas/refresco.sql, que re-resuelve la dimensión en cada
-- carga.

ALTER TABLE hogares.dim_pais_reportado
    DROP CONSTRAINT dim_pais_reportado_estado_resolucion_check,
    DROP CONSTRAINT dim_pais_reportado_check;

ALTER TABLE hogares.dim_pais_reportado
    ADD CONSTRAINT dim_pais_reportado_estado_resolucion_check CHECK (estado_resolucion IN (
        'RESUELTA', 'RESUELTA_POR_ALIAS', 'PAIS_SIN_CODIGO_ISO', 'NO_RESUELTA')),
    ADD CONSTRAINT dim_pais_reportado_check CHECK (
        (estado_resolucion IN ('RESUELTA', 'RESUELTA_POR_ALIAS')) = (pais_id IS NOT NULL));

COMMENT ON TABLE hogares.dim_pais_reportado IS 'País tal como lo publica cada fuente (código y nombre literales) y su resolución contra ref.dim_pais por código ISO 3166-1 numérico, directo o por ref.alias_codigo_pais. Patrón G12: la llave del hecho nunca es NULL aunque el país no esté en ref.';
COMMENT ON COLUMN hogares.dim_pais_reportado.pais_id IS 'País en ref.dim_pais: por codigo_numerico o, si no aparece, por ref.alias_codigo_pais. NULL en PAIS_SIN_CODIGO_ISO y NO_RESUELTA.';
COMMENT ON COLUMN hogares.dim_pais_reportado.estado_resolucion IS 'RESUELTA (código vigente en ref.dim_pais), RESUELTA_POR_ALIAS (código que ISO cambió, en ref.alias_codigo_pais; p. ej. 736 SUDÁN → 729), PAIS_SIN_CODIGO_ISO (país sin código numérico ISO, que ref no admite; p. ej. 689 KOSOVO) o NO_RESUELTA (código que ref no tiene: revisar). No se infiere el país.';

UPDATE meta_hogares.regla_calidad
SET descripcion = 'Todo código de país de remesas resuelve contra ref (directo o por alias) o es un país sin código ISO conocido',
    consulta = $q$SELECT * FROM hogares.dim_pais_reportado WHERE fuente = 'bce_remesas' AND estado_resolucion = 'NO_RESUELTA'$q$
WHERE codigo = 'REM_P1';
