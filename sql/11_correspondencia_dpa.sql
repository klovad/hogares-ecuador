-- Códigos históricos de parroquia resueltos con ref.correspondencia_dpa (empresas-ecuador,
-- decisión E13: solo códigos con evidencia en los clasificadores geográficos del INEC).
-- Nuevo estado RESUELTA_POR_CORRESPONDENCIA: la fila apunta a la parroquia vigente y su
-- cantón; el tipo de cambio (y si cambia de cantón) se lee en ref.correspondencia_dpa.

ALTER TABLE hogares.dim_ubicacion_reportada
    DROP CONSTRAINT dim_ubicacion_reportada_estado_resolucion_check,
    DROP CONSTRAINT dim_ubicacion_reportada_check;

ALTER TABLE hogares.dim_ubicacion_reportada
    ADD CONSTRAINT dim_ubicacion_reportada_estado_resolucion_check CHECK (estado_resolucion IN (
        'RESUELTA', 'RESUELTA_POR_CORRESPONDENCIA', 'CODIGO_SIN_EQUIVALENTE_DPA')),
    ADD CONSTRAINT dim_ubicacion_reportada_check CHECK (
        estado_resolucion = 'CODIGO_SIN_EQUIVALENTE_DPA' OR (canton_id IS NOT NULL AND
        (nivel = 'CANTON' OR parroquia_id IS NOT NULL)));

-- Re-resolver lo ya cargado (las cargas nuevas lo hacen en nucleo/geografia.py).
UPDATE hogares.dim_ubicacion_reportada u
SET parroquia_id = p.parroquia_id,
    canton_id = p.canton_id,
    estado_resolucion = 'RESUELTA_POR_CORRESPONDENCIA'
FROM ref.correspondencia_dpa c
JOIN ref.dim_parroquia p ON p.codigo_inec = c.codigo_vigente
WHERE u.nivel = 'PARROQUIA'
  AND u.codigo_reportado = c.codigo_historico
  AND u.estado_resolucion = 'CODIGO_SIN_EQUIVALENTE_DPA';

COMMENT ON TABLE hogares.dim_ubicacion_reportada IS 'Ubicación literal de cada fuente (código y nombre tal como vienen) y su resolución contra ref.dim_parroquia / ref.dim_canton (DPA 2026). Un código histórico con correspondencia oficial en ref.correspondencia_dpa queda RESUELTA_POR_CORRESPONDENCIA. Patrón G12: un código sin equivalente queda con estado CODIGO_SIN_EQUIVALENTE_DPA y conserva el cantón si la fuente lo publica.';
COMMENT ON COLUMN hogares.dim_ubicacion_reportada.canton_id IS 'Cantón resuelto: el de la parroquia vigente en ref (también si se llegó por correspondencia, aunque la fuente publicara otro cantón) o, si el código no tiene equivalente, el cantón que publica la propia fuente. NULL solo si tampoco se resuelve.';
COMMENT ON COLUMN hogares.dim_ubicacion_reportada.parroquia_id IS 'Parroquia vigente en ref.dim_parroquia, directa o por ref.correspondencia_dpa; NULL en nivel CANTON o si el código no tiene equivalente en la DPA 2026.';
COMMENT ON COLUMN hogares.dim_ubicacion_reportada.estado_resolucion IS 'RESUELTA (código vigente en la DPA 2026), RESUELTA_POR_CORRESPONDENCIA (código histórico; ver tipo_cambio y cambia_canton en ref.correspondencia_dpa con codigo_historico = codigo_reportado) o CODIGO_SIN_EQUIVALENTE_DPA (ni vigente ni con correspondencia oficial).';
