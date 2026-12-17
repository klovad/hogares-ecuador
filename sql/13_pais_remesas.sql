-- País de las remesas enlazado a ref.dim_pais (empresas-ecuador; pedido conjunto con
-- banco_central). El BCE publica el código ISO 3166-1 numérico: se resuelve por código, no
-- por nombre (los nombres del BCE y de ref difieren solo en la redacción). Patrón G12: el
-- hecho apunta a una dimensión de país reportado y nunca lleva una llave NULL; un código que
-- ref no tiene queda NO_RESUELTA, sin inferir (G7).

CREATE TABLE IF NOT EXISTS hogares.dim_pais_reportado (
    pais_reportado_id  SERIAL PRIMARY KEY,
    fuente             TEXT NOT NULL,
    codigo_reportado   CHAR(3) NOT NULL,
    nombre_reportado   TEXT NOT NULL,
    pais_id            SMALLINT REFERENCES ref.dim_pais,
    estado_resolucion  TEXT NOT NULL CHECK (estado_resolucion IN ('RESUELTA', 'NO_RESUELTA')),
    UNIQUE (fuente, codigo_reportado),
    CHECK ((estado_resolucion = 'RESUELTA') = (pais_id IS NOT NULL))
);
COMMENT ON TABLE hogares.dim_pais_reportado IS 'País tal como lo publica cada fuente (código y nombre literales) y su resolución contra ref.dim_pais por código ISO 3166-1 numérico. Patrón G12: la llave del hecho nunca es NULL aunque el país no esté en ref.';
COMMENT ON COLUMN hogares.dim_pais_reportado.pais_reportado_id IS 'Llave sustituta.';
COMMENT ON COLUMN hogares.dim_pais_reportado.fuente IS 'Clave de la fuente en src/hogares_ecuador/fuentes (p. ej. bce_remesas).';
COMMENT ON COLUMN hogares.dim_pais_reportado.codigo_reportado IS 'Código ISO 3166-1 numérico literal de la fuente, con ceros a la izquierda (840 = Estados Unidos).';
COMMENT ON COLUMN hogares.dim_pais_reportado.nombre_reportado IS 'Nombre literal de la fuente en la última carga. El nombre normalizado está en ref.dim_pais.nombre.';
COMMENT ON COLUMN hogares.dim_pais_reportado.pais_id IS 'País en ref.dim_pais (codigo_numerico = codigo_reportado); NULL solo si estado_resolucion = NO_RESUELTA.';
COMMENT ON COLUMN hogares.dim_pais_reportado.estado_resolucion IS 'RESUELTA (el código existe en ref.dim_pais) o NO_RESUELTA (ref no tiene el código; p. ej. 736 SUDÁN, código ISO anterior a 2011, o 689 KOSOVO, que no es ISO). No se infiere el país.';

INSERT INTO hogares.dim_pais_reportado (fuente, codigo_reportado, nombre_reportado, pais_id,
    estado_resolucion)
SELECT DISTINCT ON (f.codigo_pais) 'bce_remesas', f.codigo_pais, f.pais, p.pais_id,
       CASE WHEN p.pais_id IS NULL THEN 'NO_RESUELTA' ELSE 'RESUELTA' END
FROM hogares.fact_remesas_mes f
LEFT JOIN ref.dim_pais p ON p.codigo_numerico = f.codigo_pais
ORDER BY f.codigo_pais, f.fecha_id DESC
ON CONFLICT (fuente, codigo_reportado) DO NOTHING;

ALTER TABLE hogares.fact_remesas_mes
    ADD COLUMN IF NOT EXISTS pais_reportado_id INT REFERENCES hogares.dim_pais_reportado;

UPDATE hogares.fact_remesas_mes f
SET pais_reportado_id = d.pais_reportado_id
FROM hogares.dim_pais_reportado d
WHERE d.fuente = 'bce_remesas' AND d.codigo_reportado = f.codigo_pais
  AND f.pais_reportado_id IS NULL;

ALTER TABLE hogares.fact_remesas_mes ALTER COLUMN pais_reportado_id SET NOT NULL;
CREATE INDEX IF NOT EXISTS fact_remesas_mes_pais_idx ON hogares.fact_remesas_mes (pais_reportado_id);

COMMENT ON COLUMN hogares.fact_remesas_mes.pais_reportado_id IS 'País de origen o destino (dim_pais_reportado → ref.dim_pais).';
COMMENT ON COLUMN hogares.fact_remesas_mes.codigo_pais IS 'Código ISO 3166-1 numérico del país, literal del BCE. El enlace a ref.dim_pais está en pais_reportado_id.';

CREATE OR REPLACE VIEW hogares.vw_remesas_pais_mes AS
SELECT f.fecha_id, d.pais_reportado_id, d.pais_id, p.alfa3,
       coalesce(p.nombre, d.nombre_reportado) AS pais, d.estado_resolucion, f.tipo_transaccion,
       sum(f.monto_usd) AS monto_usd, sum(f.giros_n) AS giros_n
FROM hogares.fact_remesas_mes f
JOIN hogares.dim_pais_reportado d USING (pais_reportado_id)
LEFT JOIN ref.dim_pais p USING (pais_id)
GROUP BY f.fecha_id, d.pais_reportado_id, d.pais_id, p.alfa3, coalesce(p.nombre, d.nombre_reportado),
         d.estado_resolucion, f.tipo_transaccion;
COMMENT ON VIEW hogares.vw_remesas_pais_mes IS 'Remesas por país de origen o destino y mes, con el país de ref.dim_pais (alfa-3 y nombre en español). Los códigos sin equivalente en ref salen con su nombre literal y estado NO_RESUELTA. Para cruzar con la IED y el comercio exterior por país de banco_central.';

INSERT INTO meta_hogares.regla_calidad (codigo, descripcion, tabla, severidad, consulta) VALUES
('REM_P1', 'Todo país de remesas está en ref.dim_pais', 'hogares.dim_pais_reportado', 'WARN',
 $q$SELECT * FROM hogares.dim_pais_reportado WHERE fuente = 'bce_remesas' AND estado_resolucion <> 'RESUELTA'$q$),
('REM_P2', 'Un código de país no cambia de nombre literal entre cargas', 'hogares.fact_remesas_mes', 'WARN',
 $q$SELECT codigo_pais, array_agg(DISTINCT pais) FROM hogares.fact_remesas_mes
    GROUP BY codigo_pais HAVING count(DISTINCT pais) > 1$q$)
ON CONFLICT (codigo) DO NOTHING;
