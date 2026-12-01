-- MIES/MTDH bonos y pensiones (docs/fuentes/mies_bonos.md) y Registro Social, hogares
-- (docs/fuentes/registro_social.md).

-- Bonos: la fuente es un listado de beneficiarios anónimos sin identificador ni monto. Se
-- carga agregado por todas sus columnas (beneficiarios_n). Decisión H5: sin monto.
CREATE TABLE IF NOT EXISTS staging_hogares.transferencia_mes (
    anio                 SMALLINT NOT NULL,
    mes                  SMALLINT NOT NULL CHECK (mes BETWEEN 1 AND 12),
    zona_planificacion   TEXT NOT NULL,
    distrito_mies        TEXT NOT NULL,
    codigo_canton        CHAR(4) NOT NULL,
    codigo_parroquia     CHAR(6) NOT NULL,
    parroquia_nombre     TEXT NOT NULL,
    area                 TEXT NOT NULL,
    tipo_beneficio       TEXT NOT NULL,
    edad                 TEXT NOT NULL,
    sexo                 TEXT NOT NULL,
    tipo_discapacidad    TEXT NOT NULL,
    porcentaje_discapacidad TEXT NOT NULL,
    etnia                TEXT NOT NULL,
    beneficiarios_n      INT NOT NULL CHECK (beneficiarios_n > 0),
    source_file          TEXT NOT NULL,
    fecha_carga          TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_actualizacion  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (anio, mes, zona_planificacion, distrito_mies, codigo_parroquia, area,
                 tipo_beneficio, edad, sexo, tipo_discapacidad, porcentaje_discapacidad, etnia)
);

CREATE TABLE IF NOT EXISTS hogares.dim_beneficio (
    beneficio_id    SERIAL PRIMARY KEY,
    tipo_beneficio  TEXT NOT NULL UNIQUE
);
COMMENT ON TABLE hogares.dim_beneficio IS 'Tipos de bono o pensión, literal del MIES/MTDH (TIPOBENEFICIO).';
COMMENT ON COLUMN hogares.dim_beneficio.tipo_beneficio IS 'Nombre literal del beneficio.';

CREATE TABLE IF NOT EXISTS hogares.fact_transferencia_mes (
    fecha_id                 INT NOT NULL REFERENCES ref.dim_fecha,
    ubicacion_id             INT NOT NULL REFERENCES hogares.dim_ubicacion_reportada,
    beneficio_id             INT NOT NULL REFERENCES hogares.dim_beneficio,
    zona_planificacion       TEXT NOT NULL,
    distrito_mies            TEXT NOT NULL,
    area                     TEXT NOT NULL,
    edad                     TEXT NOT NULL,
    sexo                     TEXT NOT NULL,
    tipo_discapacidad        TEXT NOT NULL,
    porcentaje_discapacidad  TEXT NOT NULL,
    etnia                    TEXT NOT NULL,
    beneficiarios_n          INT NOT NULL CHECK (beneficiarios_n > 0),
    source_file              TEXT NOT NULL,
    fecha_carga              TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (fecha_id, ubicacion_id, beneficio_id, zona_planificacion, distrito_mies, area,
                 edad, sexo, tipo_discapacidad, porcentaje_discapacidad, etnia)
);
CREATE INDEX IF NOT EXISTS fact_transferencia_mes_ubic_idx ON hogares.fact_transferencia_mes (ubicacion_id);
COMMENT ON TABLE hogares.fact_transferencia_mes IS 'Beneficiarios de bonos y pensiones del MIES/MTDH por mes, parroquia y características. Fuente: datos abiertos MIES/MTDH (CKAN), un CSV por mes publicado por trimestre. La fuente no publica identificador ni monto (decisión H5): solo se cuentan beneficiarios. Las parroquias urbanas vienen agregadas en la cabecera cantonal.';
COMMENT ON COLUMN hogares.fact_transferencia_mes.fecha_id IS 'Último día del mes del archivo (AAAAMMDD).';
COMMENT ON COLUMN hogares.fact_transferencia_mes.ubicacion_id IS 'Parroquia publicada (idparr17, con ceros restituidos).';
COMMENT ON COLUMN hogares.fact_transferencia_mes.beneficio_id IS 'Tipo de beneficio (dim_beneficio).';
COMMENT ON COLUMN hogares.fact_transferencia_mes.zona_planificacion IS 'Zona de planificación literal (zonas_plani).';
COMMENT ON COLUMN hogares.fact_transferencia_mes.distrito_mies IS 'Unidad desconcentrada del MIES (distritomies).';
COMMENT ON COLUMN hogares.fact_transferencia_mes.area IS 'URBANO o RURAL (AREA_VIE).';
COMMENT ON COLUMN hogares.fact_transferencia_mes.edad IS 'Edad en años, literal; vacío cuando la fuente no la publica (coincide con sexo "No consta en el Registro Civil").';
COMMENT ON COLUMN hogares.fact_transferencia_mes.sexo IS 'MUJER, HOMBRE o "No consta en el Registro Civil".';
COMMENT ON COLUMN hogares.fact_transferencia_mes.tipo_discapacidad IS 'Tipo de discapacidad (TIPO_DISCA_CONA); vacío si no aplica.';
COMMENT ON COLUMN hogares.fact_transferencia_mes.porcentaje_discapacidad IS 'Porcentaje de discapacidad literal; vacío si no aplica.';
COMMENT ON COLUMN hogares.fact_transferencia_mes.etnia IS 'Autoidentificación étnica literal.';
COMMENT ON COLUMN hogares.fact_transferencia_mes.beneficiarios_n IS 'Número de beneficiarios (filas del listado con esas características).';
COMMENT ON COLUMN hogares.fact_transferencia_mes.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_transferencia_mes.fecha_carga IS 'Momento de la carga.';

CREATE OR REPLACE VIEW hogares.vw_transferencias_canton_mes AS
SELECT f.fecha_id, u.canton_id, b.tipo_beneficio, sum(f.beneficiarios_n) AS beneficiarios_n
FROM hogares.fact_transferencia_mes f
JOIN hogares.dim_ubicacion_reportada u USING (ubicacion_id)
JOIN hogares.dim_beneficio b USING (beneficio_id)
GROUP BY f.fecha_id, u.canton_id, b.tipo_beneficio;
COMMENT ON VIEW hogares.vw_transferencias_canton_mes IS 'Beneficiarios de bonos y pensiones por cantón, mes y tipo de beneficio.';

-- Registro Social: cubo agregado por parroquia que publica la URS.
CREATE TABLE IF NOT EXISTS staging_hogares.registro_social_hogar (
    fecha_corte          DATE NOT NULL,
    codigo_parroquia     CHAR(6) NOT NULL,
    parroquia_nombre     TEXT NOT NULL,
    codigo_canton        CHAR(4) NOT NULL,
    s1_id03 TEXT NOT NULL, s3_vi02 TEXT NOT NULL, s3_vi05_est TEXT NOT NULL,
    s3_vi04_est TEXT NOT NULL, s3_vi03_est TEXT NOT NULL, s3_vi05 TEXT NOT NULL,
    s3_vi04 TEXT NOT NULL, s3_vi03 TEXT NOT NULL, s3_vi01 TEXT NOT NULL, s4_ho08 TEXT NOT NULL,
    s4_ho17 TEXT NOT NULL, s4_ho16 TEXT NOT NULL, s4_ho06 TEXT NOT NULL, s4_ho01 TEXT NOT NULL,
    s4_ho19 TEXT NOT NULL, s4_ho12 TEXT NOT NULL, s4_ho21 TEXT NOT NULL, s4_ho22 TEXT NOT NULL,
    decil TEXT NOT NULL, tipo_pob_irs25 TEXT NOT NULL,
    hogares_n            INT NOT NULL,
    nucleos_n            INT NOT NULL,
    personas_n           INT NOT NULL,
    source_file          TEXT NOT NULL,
    fecha_carga          TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_actualizacion  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (fecha_corte, codigo_parroquia, s1_id03, s3_vi02, s3_vi05_est, s3_vi04_est,
                 s3_vi03_est, s3_vi05, s3_vi04, s3_vi03, s3_vi01, s4_ho08, s4_ho17, s4_ho16,
                 s4_ho06, s4_ho01, s4_ho19, s4_ho12, s4_ho21, s4_ho22, decil, tipo_pob_irs25)
);

CREATE TABLE IF NOT EXISTS hogares.fact_registro_social_corte (
    fecha_id      INT NOT NULL REFERENCES ref.dim_fecha,
    ubicacion_id  INT NOT NULL REFERENCES hogares.dim_ubicacion_reportada,
    s1_id03 TEXT NOT NULL, s3_vi02 TEXT NOT NULL, s3_vi05_est TEXT NOT NULL,
    s3_vi04_est TEXT NOT NULL, s3_vi03_est TEXT NOT NULL, s3_vi05 TEXT NOT NULL,
    s3_vi04 TEXT NOT NULL, s3_vi03 TEXT NOT NULL, s3_vi01 TEXT NOT NULL, s4_ho08 TEXT NOT NULL,
    s4_ho17 TEXT NOT NULL, s4_ho16 TEXT NOT NULL, s4_ho06 TEXT NOT NULL, s4_ho01 TEXT NOT NULL,
    s4_ho19 TEXT NOT NULL, s4_ho12 TEXT NOT NULL, s4_ho21 TEXT NOT NULL, s4_ho22 TEXT NOT NULL,
    decil         SMALLINT NOT NULL CHECK (decil BETWEEN 1 AND 10),
    tipo_pobreza  TEXT NOT NULL,
    hogares_n     INT NOT NULL CHECK (hogares_n >= 0),
    nucleos_n     INT NOT NULL CHECK (nucleos_n >= 0),
    personas_n    INT NOT NULL CHECK (personas_n >= 0),
    source_file   TEXT NOT NULL,
    fecha_carga   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (fecha_id, ubicacion_id, s1_id03, s3_vi02, s3_vi05_est, s3_vi04_est, s3_vi03_est,
                 s3_vi05, s3_vi04, s3_vi03, s3_vi01, s4_ho08, s4_ho17, s4_ho16, s4_ho06, s4_ho01,
                 s4_ho19, s4_ho12, s4_ho21, s4_ho22, decil, tipo_pobreza)
);
CREATE INDEX IF NOT EXISTS fact_registro_social_ubic_idx ON hogares.fact_registro_social_corte (ubicacion_id);
COMMENT ON TABLE hogares.fact_registro_social_corte IS 'Cubo de hogares del Registro Social por corte, parroquia, características de vivienda (s3_*) y hogar (s4_*), decil y tipo de pobreza según el Índice del Registro Social 2025. Fuente: URS, datos abiertos urs_hogares (hogares_rs18.csv), base agregada a nivel de parroquia. Las categorías son códigos literales; su descripción está en dim_categoria (fuente registro_social).';
COMMENT ON COLUMN hogares.fact_registro_social_corte.fecha_id IS 'Fecha de corte de la base (p. ej. 20260106).';
COMMENT ON COLUMN hogares.fact_registro_social_corte.ubicacion_id IS 'Parroquia (s1_id06_cod); las urbanas vienen agregadas en la cabecera cantonal.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s1_id03 IS 'Área de la vivienda (1 Urbano, 2 Rural). Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s3_vi02 IS 'VI02. Vía de acceso principal a la vivienda. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s3_vi05_est IS 'VI05est. Estado de la pared. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s3_vi04_est IS 'VI04est. Estado del piso. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s3_vi03_est IS 'VI03est. Estado del techo. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s3_vi05 IS 'VI05. Material de la pared. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s3_vi04 IS 'VI04. Material del piso. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s3_vi03 IS 'VI03. Material del techo. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s3_vi01 IS 'VI01. Tipo de vivienda. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s4_ho08 IS 'HO08. Agua que usan para beber en este hogar. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s4_ho17 IS 'HO17. El hogar cocina principalmente con. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s4_ho16 IS 'HO16. Eliminación de basura en el hogar. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s4_ho06 IS 'HO06. De dónde proviene el agua que recibe el hogar. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s4_ho01 IS 'HO01. Vivienda que ocupa el hogar. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s4_ho19 IS 'HO19. Alumbrado que cuenta el hogar. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s4_ho12 IS 'HO12. Servicio higiénico que cuenta el hogar. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s4_ho21 IS 'HO21. Dispone el hogar de servicio de internet. Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.s4_ho22 IS 'HO22. Tiene acceso el hogar a televisión por cable/satelital (-1 = pregunta que ya no se recopila en el Formulario RS2025). Códigos en dim_categoria.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.decil IS 'Decil del Índice del Registro Social (1 = más pobre).';
COMMENT ON COLUMN hogares.fact_registro_social_corte.tipo_pobreza IS 'Literal tipo_pob_irs25: No pobre, Pobre moderado, Pobre extremo.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.hogares_n IS 'Hogares en la celda (tot_hogares).';
COMMENT ON COLUMN hogares.fact_registro_social_corte.nucleos_n IS 'Núcleos familiares en la celda (tot_nucleos).';
COMMENT ON COLUMN hogares.fact_registro_social_corte.personas_n IS 'Personas en la celda (tot_personas).';
COMMENT ON COLUMN hogares.fact_registro_social_corte.source_file IS 'Archivo de origen, relativo a data/raw/.';
COMMENT ON COLUMN hogares.fact_registro_social_corte.fecha_carga IS 'Momento de la carga.';

INSERT INTO meta_hogares.regla_calidad (codigo, descripcion, tabla, severidad, consulta) VALUES
('MIE_G1', 'Toda ubicación de bonos tiene al menos el cantón resuelto', 'hogares.dim_ubicacion_reportada', 'ERROR',
 $q$SELECT * FROM hogares.dim_ubicacion_reportada WHERE fuente = 'mies_bonos' AND canton_id IS NULL$q$),
('MIE_C1', 'El total de beneficiarios no varía más de ±30% frente al mes anterior', 'hogares.fact_transferencia_mes', 'WARN',
 $q$SELECT fecha_id, total, anterior FROM (
      SELECT fecha_id, sum(beneficiarios_n) AS total, lag(sum(beneficiarios_n)) OVER (ORDER BY fecha_id) AS anterior
      FROM hogares.fact_transferencia_mes GROUP BY fecha_id) x
    WHERE anterior > 0 AND abs(total::numeric / anterior - 1) > 0.30$q$),
('URS_G1', 'Toda ubicación del Registro Social tiene al menos el cantón resuelto', 'hogares.dim_ubicacion_reportada', 'ERROR',
 $q$SELECT * FROM hogares.dim_ubicacion_reportada WHERE fuente = 'registro_social' AND canton_id IS NULL$q$),
('URS_D1', 'Todo código categórico del Registro Social existe en dim_categoria', 'hogares.fact_registro_social_corte', 'WARN',
 $q$SELECT DISTINCT v.variable, v.codigo FROM (
      SELECT 's3_vi01' AS variable, s3_vi01 AS codigo FROM hogares.fact_registro_social_corte
      UNION SELECT 's3_vi02', s3_vi02 FROM hogares.fact_registro_social_corte
      UNION SELECT 's4_ho22', s4_ho22 FROM hogares.fact_registro_social_corte) v
    LEFT JOIN hogares.dim_categoria c ON c.fuente = 'registro_social' AND c.variable = v.variable AND c.codigo = v.codigo
    WHERE c.categoria_id IS NULL$q$)
ON CONFLICT (codigo) DO NOTHING;
