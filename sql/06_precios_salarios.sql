-- Salarios (BCE IEM 4.2.2), canasta (INEC CFBC) e IPC (INEC, base jul 2025 – jun 2026 = 100).
-- Perfiles: docs/fuentes/bce_iem_salarios.md, inec_canasta.md, inec_ipc.md. Decisiones H4, H7.

-- ---------------------------------------------------------------- Salarios
CREATE TABLE IF NOT EXISTS staging_hogares.salario_mes (
    anio                      SMALLINT NOT NULL,
    mes                       SMALLINT NOT NULL CHECK (mes BETWEEN 1 AND 12),
    edicion_iem               INT NOT NULL,
    sbu_usd                   NUMERIC(12, 4) NOT NULL,
    decimo_tercero_usd        NUMERIC(12, 4),
    decimo_cuarto_usd         NUMERIC(12, 4),
    componentes_proceso_usd   NUMERIC(12, 4),
    total_usd                 NUMERIC(12, 4),
    registro_oficial          TEXT,
    source_file               TEXT NOT NULL,
    fecha_carga               TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_actualizacion       TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (anio, mes, edicion_iem)
);

CREATE TABLE IF NOT EXISTS hogares.fact_salario_mes (
    fecha_id                  INT PRIMARY KEY REFERENCES ref.dim_fecha,
    sbu_usd                   NUMERIC(12, 4) NOT NULL CHECK (sbu_usd > 0),
    decimo_tercero_usd        NUMERIC(12, 4),
    decimo_cuarto_usd         NUMERIC(12, 4),
    componentes_proceso_usd   NUMERIC(12, 4),
    total_usd                 NUMERIC(12, 4),
    en_proceso_unificacion    BOOLEAN NOT NULL,
    registro_oficial          TEXT,
    edicion_iem               INT NOT NULL,
    source_file               TEXT NOT NULL,
    fecha_carga               TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE hogares.fact_salario_mes IS 'Salario Básico Unificado (SBU) y componentes salariales del sector privado por mes. Fuente: BCE, Información Estadística Mensual, cuadro 4.2.2 (fuente declarada: Ministerio de Trabajo). Cada mes se toma de la edición más reciente que lo contiene. Decisión H7: es un hecho porque el valor cambia cada año. El salario real del BCE no se guarda (depende de la base del IPC de cada edición): ver vw_salario_real_mes.';
COMMENT ON COLUMN hogares.fact_salario_mes.fecha_id IS 'Último día del mes (AAAAMMDD).';
COMMENT ON COLUMN hogares.fact_salario_mes.sbu_usd IS 'Remuneraciones Unificadas (SBU) en dólares por mes. En 2002–2006 es la parte ya unificada, no comparable con años siguientes.';
COMMENT ON COLUMN hogares.fact_salario_mes.decimo_tercero_usd IS 'Décima tercera remuneración publicada en el mes en que se paga (diciembre); NULL en los demás meses porque la fuente no publica valor.';
COMMENT ON COLUMN hogares.fact_salario_mes.decimo_cuarto_usd IS 'Décima cuarta remuneración en el mes de pago según el calendario de Sierra y Amazonía (agosto; en Costa e Insular se paga en marzo). NULL en los demás meses.';
COMMENT ON COLUMN hogares.fact_salario_mes.componentes_proceso_usd IS 'Componentes salariales en proceso de incorporación a las remuneraciones (solo ediciones de 2002–2006).';
COMMENT ON COLUMN hogares.fact_salario_mes.total_usd IS 'TOTAL del cuadro: suma de los componentes pagados en el mes.';
COMMENT ON COLUMN hogares.fact_salario_mes.en_proceso_unificacion IS 'true para 2002–2006 (cuadro "en proceso de unificación").';
COMMENT ON COLUMN hogares.fact_salario_mes.registro_oficial IS 'Publicación oficial del acuerdo citada en la nota al pie del cuadro para ese año (Registro Oficial o Boletín Diario); NULL si el cuadro no la cita.';
COMMENT ON COLUMN hogares.fact_salario_mes.edicion_iem IS 'Número de la edición de la IEM de la que se tomó el dato.';
COMMENT ON COLUMN hogares.fact_salario_mes.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_salario_mes.fecha_carga IS 'Momento de la carga.';

-- ---------------------------------------------------------------- Canasta
CREATE TABLE IF NOT EXISTS staging_hogares.canasta_mes (
    anio                 SMALLINT NOT NULL,
    mes                  SMALLINT NOT NULL CHECK (mes BETWEEN 1 AND 12),
    dominio              TEXT NOT NULL,
    nivel                TEXT NOT NULL,
    codigo_rubro         TEXT NOT NULL,
    descripcion          TEXT NOT NULL,
    version_canasta      TEXT NOT NULL,
    costo_usd            NUMERIC(14, 6) NOT NULL,
    source_file          TEXT NOT NULL,
    fecha_carga          TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_actualizacion  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (anio, mes, dominio, nivel, codigo_rubro, version_canasta)
);

CREATE TABLE IF NOT EXISTS hogares.fact_canasta_mes (
    fecha_id         INT NOT NULL REFERENCES ref.dim_fecha,
    dominio_id       INT NOT NULL REFERENCES hogares.dim_dominio_estadistico,
    nivel            TEXT NOT NULL CHECK (nivel IN ('General', 'Grupo', 'Subgrupo')),
    codigo_rubro     TEXT NOT NULL,
    descripcion      TEXT NOT NULL,
    version_canasta  TEXT NOT NULL CHECK (version_canasta IN ('CFB 1982', 'CFBC 2026')),
    costo_usd        NUMERIC(14, 6) NOT NULL CHECK (costo_usd >= 0),
    source_file      TEXT NOT NULL,
    fecha_carga      TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (fecha_id, dominio_id, nivel, codigo_rubro, version_canasta)
);
COMMENT ON TABLE hogares.fact_canasta_mes IS 'Costo de la Canasta Familiar Básica por mes, dominio y rubro. Fuente: INEC, tabulados CFBC (1.Costo_serie: total nacional desde 2000; 2.Costo_dominios: por ciudad, región y rubro). La CFBC 2026 reemplaza a la CFB de 1982 desde julio de 2026 y la serie no es comparable entre versiones.';
COMMENT ON COLUMN hogares.fact_canasta_mes.fecha_id IS 'Último día del mes (AAAAMMDD).';
COMMENT ON COLUMN hogares.fact_canasta_mes.dominio_id IS 'Ciudad, región o Nacional (dim_dominio_estadistico, fuente inec_canasta).';
COMMENT ON COLUMN hogares.fact_canasta_mes.nivel IS 'General, Grupo o Subgrupo (literal; clasificación propia de la canasta, no CCIF).';
COMMENT ON COLUMN hogares.fact_canasta_mes.codigo_rubro IS 'Código del rubro (0 = total, 01 grupo, 0101 subgrupo).';
COMMENT ON COLUMN hogares.fact_canasta_mes.descripcion IS 'Descripción literal del rubro.';
COMMENT ON COLUMN hogares.fact_canasta_mes.version_canasta IS 'CFB 1982 (hasta junio de 2026) o CFBC 2026 (desde julio de 2026).';
COMMENT ON COLUMN hogares.fact_canasta_mes.costo_usd IS 'Costo mensual en dólares corrientes.';
COMMENT ON COLUMN hogares.fact_canasta_mes.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_canasta_mes.fecha_carga IS 'Momento de la carga.';

-- ---------------------------------------------------------------- IPC
CREATE TABLE IF NOT EXISTS hogares.dim_ccif (
    ccif_id         SERIAL PRIMARY KEY,
    version_ccif    TEXT NOT NULL,
    codigo          TEXT NOT NULL,
    nivel           TEXT NOT NULL,
    codigo_padre    TEXT,
    descripcion     TEXT NOT NULL,
    alimento        TEXT,
    iva             TEXT,
    bien_servicio   TEXT,
    combustible     TEXT,
    UNIQUE (version_ccif, codigo)
);
COMMENT ON TABLE hogares.dim_ccif IS 'Árbol de la Clasificación del Consumo Individual por Finalidades usado por el IPC. version_ccif = CCIF2018 (IPC base jul 2025 – jun 2026: 13 divisiones, 43 grupos, 90 clases, 156 subclases, 348 productos) o CCIF1999 (IPC base 2014, solo los códigos del anexo de empalme).';
COMMENT ON COLUMN hogares.dim_ccif.version_ccif IS 'CCIF2018 o CCIF1999.';
COMMENT ON COLUMN hogares.dim_ccif.codigo IS 'Código CCIF (0 = índice general; 2 dígitos división … 7 dígitos producto).';
COMMENT ON COLUMN hogares.dim_ccif.nivel IS 'General, División, Grupo, Clase, Subclase o Producto (literal de la fuente, con mayúscula inicial).';
COMMENT ON COLUMN hogares.dim_ccif.codigo_padre IS 'Código del nivel inmediato superior (prefijo del código).';
COMMENT ON COLUMN hogares.dim_ccif.descripcion IS 'Descripción literal.';
COMMENT ON COLUMN hogares.dim_ccif.alimento IS 'Marca de la fuente para productos: Alimento / No alimento.';
COMMENT ON COLUMN hogares.dim_ccif.iva IS 'Marca de la fuente para productos: Con IVA / Sin IVA.';
COMMENT ON COLUMN hogares.dim_ccif.bien_servicio IS 'Marca de la fuente para productos: Bien / Servicio.';
COMMENT ON COLUMN hogares.dim_ccif.combustible IS 'Marca de la fuente para productos: Combustible / No Combustible.';

CREATE TABLE IF NOT EXISTS hogares.puente_ccif_1999_2018 (
    codigo_1999  TEXT NOT NULL,
    codigo_2018  TEXT NOT NULL,
    PRIMARY KEY (codigo_1999, codigo_2018)
);
COMMENT ON TABLE hogares.puente_ccif_1999_2018 IS 'Correspondencia CCIF 1999 (IPC base 2014) ↔ CCIF 2018 (IPC base jul 2025 – jun 2026), publicada en el Anexo 1 de la nota técnica de empalme del INEC.';
COMMENT ON COLUMN hogares.puente_ccif_1999_2018.codigo_1999 IS 'Código CCIF 1999.';
COMMENT ON COLUMN hogares.puente_ccif_1999_2018.codigo_2018 IS 'Código CCIF 2018.';

CREATE TABLE IF NOT EXISTS staging_hogares.ipc_indice (
    serie                TEXT NOT NULL,
    anio                 SMALLINT NOT NULL,
    mes                  SMALLINT NOT NULL CHECK (mes BETWEEN 1 AND 12),
    dominio              TEXT NOT NULL,
    codigo_ccif          TEXT NOT NULL,
    nivel                TEXT NOT NULL,
    descripcion          TEXT NOT NULL,
    indice               NUMERIC(20, 12) NOT NULL,
    source_file          TEXT NOT NULL,
    fecha_carga          TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_actualizacion  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (serie, anio, mes, dominio, codigo_ccif)
);

CREATE TABLE IF NOT EXISTS hogares.fact_ipc_indice_mes (
    fecha_id     INT NOT NULL REFERENCES ref.dim_fecha,
    dominio_id   INT NOT NULL REFERENCES hogares.dim_dominio_estadistico,
    ccif_id      INT NOT NULL REFERENCES hogares.dim_ccif,
    serie        TEXT NOT NULL CHECK (serie IN ('MENSUAL', 'EMPALMADA', 'GENERAL_HISTORICA')),
    base_ipc     TEXT NOT NULL,
    indice       NUMERIC(20, 12) NOT NULL CHECK (indice > 0),
    source_file  TEXT NOT NULL,
    fecha_carga  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (fecha_id, dominio_id, ccif_id, serie)
);
CREATE INDEX IF NOT EXISTS fact_ipc_indice_ccif_idx ON hogares.fact_ipc_indice_mes (ccif_id);
COMMENT ON TABLE hogares.fact_ipc_indice_mes IS 'Índice de Precios al Consumidor por mes, dominio y código CCIF. Fuente: INEC (G13: único IPC del ecosistema). Base julio 2025 – junio 2026 = 100. serie: MENSUAL = tabulado vigente, detalle hasta producto desde jul-2026; EMPALMADA = series empalmadas ene-2005 – jun-2026, hasta clase; GENERAL_HISTORICA = índice general nacional (desde 2000 en este hecho; 1969–1999 queda en staging hasta que ref.dim_fecha cubra esos años).';
COMMENT ON COLUMN hogares.fact_ipc_indice_mes.fecha_id IS 'Último día del mes (AAAAMMDD).';
COMMENT ON COLUMN hogares.fact_ipc_indice_mes.dominio_id IS 'Nacional, ciudad o región (dim_dominio_estadistico, fuente inec_ipc).';
COMMENT ON COLUMN hogares.fact_ipc_indice_mes.ccif_id IS 'Código CCIF 2018 (dim_ccif).';
COMMENT ON COLUMN hogares.fact_ipc_indice_mes.serie IS 'MENSUAL, EMPALMADA o GENERAL_HISTORICA (ver comentario de la tabla).';
COMMENT ON COLUMN hogares.fact_ipc_indice_mes.base_ipc IS 'Base del índice: jul2025-jun2026=100.';
COMMENT ON COLUMN hogares.fact_ipc_indice_mes.indice IS 'Valor del índice (número).';
COMMENT ON COLUMN hogares.fact_ipc_indice_mes.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_ipc_indice_mes.fecha_carga IS 'Momento de la carga.';

CREATE TABLE IF NOT EXISTS staging_hogares.ipc_ponderacion (
    base_ipc     TEXT NOT NULL,
    dominio      TEXT NOT NULL,
    codigo_ccif  TEXT NOT NULL,
    nivel        TEXT NOT NULL,
    descripcion  TEXT NOT NULL,
    ponderacion  NUMERIC(24, 20) NOT NULL,
    source_file  TEXT NOT NULL,
    fecha_carga  TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_actualizacion TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (base_ipc, dominio, codigo_ccif)
);

CREATE TABLE IF NOT EXISTS hogares.fact_ipc_ponderacion (
    base_ipc     TEXT NOT NULL,
    dominio_id   INT NOT NULL REFERENCES hogares.dim_dominio_estadistico,
    ccif_id      INT NOT NULL REFERENCES hogares.dim_ccif,
    ponderacion  NUMERIC(24, 20) NOT NULL CHECK (ponderacion >= 0),
    source_file  TEXT NOT NULL,
    fecha_carga  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (base_ipc, dominio_id, ccif_id)
);
COMMENT ON TABLE hogares.fact_ipc_ponderacion IS 'Estructura de la canasta del IPC: ponderación de cada código CCIF en el gasto de cada dominio. Fuente: INEC, Estructura_canasta_IPC_base_jul25-jun26.xlsx. Una vez por base.';
COMMENT ON COLUMN hogares.fact_ipc_ponderacion.base_ipc IS 'Base del IPC (jul2025-jun2026=100).';
COMMENT ON COLUMN hogares.fact_ipc_ponderacion.dominio_id IS 'Dominio (dim_dominio_estadistico, fuente inec_ipc).';
COMMENT ON COLUMN hogares.fact_ipc_ponderacion.ccif_id IS 'Código CCIF 2018.';
COMMENT ON COLUMN hogares.fact_ipc_ponderacion.ponderacion IS 'Fracción del gasto (0–1). En la columna Nacional, los productos suman 1; en cada ciudad o región, la ponderación es su participación en el gasto nacional.';
COMMENT ON COLUMN hogares.fact_ipc_ponderacion.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_ipc_ponderacion.fecha_carga IS 'Momento de la carga.';

CREATE TABLE IF NOT EXISTS hogares.fact_ipc_incidencia_mes (
    fecha_id        INT NOT NULL REFERENCES ref.dim_fecha,
    ccif_id         INT NOT NULL REFERENCES hogares.dim_ccif,
    incidencia_pct  NUMERIC(20, 14) NOT NULL,
    source_file     TEXT NOT NULL,
    fecha_carga     TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (fecha_id, ccif_id)
);
COMMENT ON TABLE hogares.fact_ipc_incidencia_mes IS 'Incidencia de cada división en la variación mensual del IPC nacional (la suma de las divisiones es la variación del índice general). Fuente: INEC, DECON_03.';
COMMENT ON COLUMN hogares.fact_ipc_incidencia_mes.fecha_id IS 'Último día del mes (AAAAMMDD).';
COMMENT ON COLUMN hogares.fact_ipc_incidencia_mes.ccif_id IS 'División CCIF 2018 o el índice general (código 0).';
COMMENT ON COLUMN hogares.fact_ipc_incidencia_mes.incidencia_pct IS 'Incidencia en puntos porcentuales.';
COMMENT ON COLUMN hogares.fact_ipc_incidencia_mes.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_ipc_incidencia_mes.fecha_carga IS 'Momento de la carga.';

CREATE TABLE IF NOT EXISTS hogares.fact_ipc_empalme (
    codigo_1999   TEXT NOT NULL,
    ccif_id       INT NOT NULL REFERENCES hogares.dim_ccif,
    dominio_id    INT NOT NULL REFERENCES hogares.dim_dominio_estadistico,
    coeficiente   NUMERIC(24, 20) NOT NULL,
    source_file   TEXT NOT NULL,
    fecha_carga   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (codigo_1999, ccif_id, dominio_id)
);
COMMENT ON TABLE hogares.fact_ipc_empalme IS 'Coeficientes con los que el INEC enlazó el IPC base 2014 (CCIF 1999) con la base jul 2025 – jun 2026 (CCIF 2018), por código y dominio. Fuente: Anexo 1 de la nota técnica de empalme.';
COMMENT ON COLUMN hogares.fact_ipc_empalme.codigo_1999 IS 'Código CCIF 1999 de la base 2014.';
COMMENT ON COLUMN hogares.fact_ipc_empalme.ccif_id IS 'Código CCIF 2018 (dim_ccif).';
COMMENT ON COLUMN hogares.fact_ipc_empalme.dominio_id IS 'Dominio del coeficiente.';
COMMENT ON COLUMN hogares.fact_ipc_empalme.coeficiente IS 'Coeficiente de empalme (número).';
COMMENT ON COLUMN hogares.fact_ipc_empalme.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_ipc_empalme.fecha_carga IS 'Momento de la carga.';

CREATE OR REPLACE VIEW hogares.vw_ipc_variacion_mes AS
SELECT f.fecha_id, f.dominio_id, f.ccif_id, f.serie, f.indice,
       (f.indice / lag(f.indice) OVER w - 1) * 100 AS variacion_mensual_pct,
       (f.indice / lag(f.indice, 12) OVER w - 1) * 100 AS variacion_anual_pct
FROM hogares.fact_ipc_indice_mes f
WINDOW w AS (PARTITION BY f.dominio_id, f.ccif_id, f.serie ORDER BY f.fecha_id);
COMMENT ON VIEW hogares.vw_ipc_variacion_mes IS 'Variación mensual y anual del IPC calculada sobre fact_ipc_indice_mes, dentro de cada serie (sin mezclar series).';

CREATE OR REPLACE VIEW hogares.vw_salario_real_mes AS
WITH ipc AS (
    SELECT f.fecha_id, f.indice,
           row_number() OVER (PARTITION BY f.fecha_id ORDER BY
               CASE f.serie WHEN 'MENSUAL' THEN 1 WHEN 'EMPALMADA' THEN 2 ELSE 3 END) AS prioridad
    FROM hogares.fact_ipc_indice_mes f
    JOIN hogares.dim_ccif c USING (ccif_id)
    JOIN hogares.dim_dominio_estadistico d USING (dominio_id)
    WHERE c.codigo = '0' AND d.codigo = 'NACIONAL')
SELECT s.fecha_id, s.sbu_usd, s.total_usd, i.indice AS ipc_indice,
       s.sbu_usd / i.indice * 100 AS sbu_real_usd,
       s.total_usd / i.indice * 100 AS total_real_usd
FROM hogares.fact_salario_mes s
JOIN ipc i ON i.fecha_id = s.fecha_id AND i.prioridad = 1;
COMMENT ON VIEW hogares.vw_salario_real_mes IS 'SBU y total salarial en dólares constantes de la base del IPC jul 2025 – jun 2026 (= nominal / IPC general nacional × 100), con el IPC de G13.';

INSERT INTO meta_hogares.regla_calidad (codigo, descripcion, tabla, severidad, consulta) VALUES
('SAL_K1', 'Un solo SBU por año', 'hogares.fact_salario_mes', 'ERROR',
 $q$SELECT fecha_id / 10000 AS anio, count(DISTINCT sbu_usd) FROM hogares.fact_salario_mes
    GROUP BY 1 HAVING count(DISTINCT sbu_usd) > 1$q$),
('SAL_K2', 'Las ediciones de la IEM que se superponen publican el mismo SBU', 'staging_hogares.salario_mes', 'ERROR',
 $q$SELECT anio, mes, count(DISTINCT sbu_usd) FROM staging_hogares.salario_mes
    GROUP BY 1, 2 HAVING count(DISTINCT sbu_usd) > 1$q$),
('SAL_F1', 'Todos los meses desde el primero hasta el último publicado están presentes', 'hogares.fact_salario_mes', 'ERROR',
 $q$SELECT d.fecha_id FROM ref.dim_fecha d
    WHERE d.es_fin_mes AND d.fecha_id BETWEEN (SELECT min(fecha_id) FROM hogares.fact_salario_mes)
                                       AND (SELECT max(fecha_id) FROM hogares.fact_salario_mes)
      AND NOT EXISTS (SELECT 1 FROM hogares.fact_salario_mes s WHERE s.fecha_id = d.fecha_id)$q$),
('SAL_R1', 'Desde 2009 cada año tiene registro_oficial', 'hogares.fact_salario_mes', 'WARN',
 $q$SELECT fecha_id / 10000 AS anio FROM hogares.fact_salario_mes WHERE fecha_id >= 20090101
    GROUP BY 1 HAVING count(registro_oficial) = 0$q$),
('CAN_D1', 'Nivel y código del rubro de la canasta son coherentes (General=0, Grupo 2 díg., Subgrupo 4 díg.)', 'hogares.fact_canasta_mes', 'ERROR',
 $q$SELECT * FROM hogares.fact_canasta_mes WHERE NOT (
      (nivel = 'General' AND codigo_rubro = '0') OR (nivel = 'Grupo' AND length(codigo_rubro) = 2)
      OR (nivel = 'Subgrupo' AND length(codigo_rubro) = 4))$q$),
('CAN_J1', 'La suma de los grupos iguala al costo total de la canasta (±0,01 USD)', 'hogares.fact_canasta_mes', 'WARN',
 $q$SELECT g.fecha_id, g.dominio_id, g.total, t.costo_usd FROM
      (SELECT fecha_id, dominio_id, version_canasta, sum(costo_usd) total FROM hogares.fact_canasta_mes
       WHERE nivel = 'Grupo' GROUP BY 1, 2, 3) g
    JOIN hogares.fact_canasta_mes t ON t.fecha_id = g.fecha_id AND t.dominio_id = g.dominio_id
     AND t.version_canasta = g.version_canasta AND t.nivel = 'General'
    WHERE abs(g.total - t.costo_usd) > 0.01$q$),
('IPC_P1', 'La ponderación nacional de los productos suma 1 (±1e-6)', 'hogares.fact_ipc_ponderacion', 'ERROR',
 $q$SELECT p.base_ipc, sum(p.ponderacion) FROM hogares.fact_ipc_ponderacion p
    JOIN hogares.dim_ccif c USING (ccif_id) JOIN hogares.dim_dominio_estadistico d USING (dominio_id)
    WHERE c.nivel = 'Producto' AND d.codigo = 'NACIONAL'
    GROUP BY 1 HAVING abs(sum(p.ponderacion) - 1) > 1e-6$q$),
('IPC_C1', 'El índice general recalculado desde los productos (Σ ponderación × índice) iguala al publicado (±0,01)', 'hogares.fact_ipc_indice_mes', 'WARN',
 $q$SELECT i.fecha_id, sum(p.ponderacion * i.indice) AS recalculado, g.indice AS publicado
    FROM hogares.fact_ipc_indice_mes i
    JOIN hogares.dim_ccif c USING (ccif_id)
    JOIN hogares.dim_dominio_estadistico d USING (dominio_id)
    JOIN hogares.fact_ipc_ponderacion p ON p.ccif_id = i.ccif_id AND p.dominio_id = i.dominio_id
    JOIN hogares.fact_ipc_indice_mes g ON g.fecha_id = i.fecha_id AND g.dominio_id = i.dominio_id AND g.serie = 'MENSUAL'
     AND g.ccif_id = (SELECT ccif_id FROM hogares.dim_ccif WHERE version_ccif = 'CCIF2018' AND codigo = '0')
    WHERE i.serie = 'MENSUAL' AND c.nivel = 'Producto' AND d.codigo = 'NACIONAL'
    GROUP BY i.fecha_id, g.indice HAVING abs(sum(p.ponderacion * i.indice) - g.indice) > 0.01$q$),
('IPC_K1', 'Todo código CCIF del índice existe en dim_ccif', 'staging_hogares.ipc_indice', 'ERROR',
 $q$SELECT DISTINCT s.codigo_ccif FROM staging_hogares.ipc_indice s
    LEFT JOIN hogares.dim_ccif c ON c.version_ccif = 'CCIF2018' AND c.codigo = s.codigo_ccif
    WHERE c.ccif_id IS NULL$q$)
ON CONFLICT (codigo) DO NOTHING;
