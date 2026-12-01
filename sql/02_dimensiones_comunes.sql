-- Dimensiones del esquema hogares que comparten varias fuentes (docs/modelo_propuesto.md §2).
-- La geografía, la fecha y la CIIU vienen de ref (dueño: empresas-ecuador) y no se copian.

-- Ubicación tal como la publicó cada fuente, con su resolución contra ref (G12: los hechos
-- nunca llevan una llave geográfica NULL; lo que no resuelve queda nombrado con su estado).
CREATE TABLE IF NOT EXISTS hogares.dim_ubicacion_reportada (
    ubicacion_id       SERIAL PRIMARY KEY,
    fuente             TEXT NOT NULL,
    nivel              TEXT NOT NULL CHECK (nivel IN ('PARROQUIA', 'CANTON')),
    codigo_reportado   TEXT NOT NULL,
    nombre_reportado   TEXT NOT NULL DEFAULT '',
    canton_id          INT REFERENCES ref.dim_canton,
    parroquia_id       INT REFERENCES ref.dim_parroquia,
    estado_resolucion  TEXT NOT NULL CHECK (estado_resolucion IN (
        'RESUELTA', 'CODIGO_SIN_EQUIVALENTE_DPA')),
    UNIQUE (fuente, nivel, codigo_reportado, nombre_reportado),
    CHECK (estado_resolucion <> 'RESUELTA' OR (canton_id IS NOT NULL AND
           (nivel = 'CANTON' OR parroquia_id IS NOT NULL)))
);
COMMENT ON TABLE hogares.dim_ubicacion_reportada IS 'Ubicación literal de cada fuente (código y nombre tal como vienen) y su resolución contra ref.dim_parroquia / ref.dim_canton (DPA 2026). Patrón G12: un código que no existe en la DPA queda con estado CODIGO_SIN_EQUIVALENTE_DPA y conserva el cantón si la fuente lo publica.';
COMMENT ON COLUMN hogares.dim_ubicacion_reportada.fuente IS 'Clave de la fuente en src/hogares_ecuador/fuentes (p. ej. bce_remesas).';
COMMENT ON COLUMN hogares.dim_ubicacion_reportada.nivel IS 'Nivel geográfico publicado por la fuente: PARROQUIA (6 dígitos) o CANTON (4 dígitos).';
COMMENT ON COLUMN hogares.dim_ubicacion_reportada.codigo_reportado IS 'Código DPA normalizado a su largo (ceros a la izquierda restituidos), tal como lo publica la fuente.';
COMMENT ON COLUMN hogares.dim_ubicacion_reportada.nombre_reportado IS 'Nombre literal publicado por la fuente; vacío si la fuente solo publica el código.';
COMMENT ON COLUMN hogares.dim_ubicacion_reportada.canton_id IS 'Cantón resuelto: el de la parroquia en ref o, si la parroquia no existe en la DPA, el cantón que publica la propia fuente. NULL solo si tampoco se resuelve.';
COMMENT ON COLUMN hogares.dim_ubicacion_reportada.parroquia_id IS 'Parroquia resuelta en ref.dim_parroquia; NULL en nivel CANTON o si el código no existe en la DPA 2026.';
COMMENT ON COLUMN hogares.dim_ubicacion_reportada.estado_resolucion IS 'RESUELTA o CODIGO_SIN_EQUIVALENTE_DPA (código literal de la fuente que la DPA 2026 no contiene; ver docs/modelo_propuesto.md §6).';

-- Dominios estadísticos que no son unidades DPA (nacional, área, región, ciudad de la
-- canasta o del IPC, dominio de la ENEMDU).
CREATE TABLE IF NOT EXISTS hogares.dim_dominio_estadistico (
    dominio_id  SERIAL PRIMARY KEY,
    fuente      TEXT NOT NULL,
    codigo      TEXT NOT NULL,
    nombre      TEXT NOT NULL,
    tipo        TEXT NOT NULL CHECK (tipo IN ('NACIONAL', 'AREA', 'REGION', 'CIUDAD', 'DOMINIO_ENCUESTA')),
    canton_id   INT REFERENCES ref.dim_canton,
    UNIQUE (fuente, codigo)
);
COMMENT ON TABLE hogares.dim_dominio_estadistico IS 'Dominios de publicación de las fuentes que no son una unidad DPA: Nacional, Urbano/Rural, Región Costa/Sierra, ciudades (canasta, IPC) y dominios de la ENEMDU.';
COMMENT ON COLUMN hogares.dim_dominio_estadistico.fuente IS 'Fuente que publica el dominio (inec_canasta, inec_ipc, inec_enemdu).';
COMMENT ON COLUMN hogares.dim_dominio_estadistico.codigo IS 'Código o nombre corto del dominio tal como lo usa la fuente.';
COMMENT ON COLUMN hogares.dim_dominio_estadistico.nombre IS 'Nombre literal del dominio.';
COMMENT ON COLUMN hogares.dim_dominio_estadistico.tipo IS 'NACIONAL, AREA, REGION, CIUDAD o DOMINIO_ENCUESTA.';
COMMENT ON COLUMN hogares.dim_dominio_estadistico.canton_id IS 'Para las ciudades, el cantón que la contiene (atributo, no llave de hechos); NULL en los demás tipos.';

-- Catálogos literales de códigos de las fuentes (Registro Social, ENEMDU, canasta).
CREATE TABLE IF NOT EXISTS hogares.dim_categoria (
    categoria_id  SERIAL PRIMARY KEY,
    fuente        TEXT NOT NULL,
    variable      TEXT NOT NULL,
    codigo        TEXT NOT NULL,
    descripcion   TEXT NOT NULL,
    UNIQUE (fuente, variable, codigo)
);
COMMENT ON TABLE hogares.dim_categoria IS 'Catálogo de categorías publicado por cada fuente (variable × código → descripción literal). No se traducen ni se agrupan.';
COMMENT ON COLUMN hogares.dim_categoria.fuente IS 'Fuente del catálogo.';
COMMENT ON COLUMN hogares.dim_categoria.variable IS 'Nombre de la variable en la fuente (p. ej. s3_vi01, condact).';
COMMENT ON COLUMN hogares.dim_categoria.codigo IS 'Código literal de la categoría.';
COMMENT ON COLUMN hogares.dim_categoria.descripcion IS 'Descripción literal publicada por la fuente.';

-- Catálogo de indicadores agregados (fórmula documentada, decisión H3).
CREATE TABLE IF NOT EXISTS hogares.dim_indicador (
    indicador_id  SERIAL PRIMARY KEY,
    codigo        TEXT NOT NULL UNIQUE,
    nombre        TEXT NOT NULL,
    unidad        TEXT NOT NULL,
    formula       TEXT NOT NULL,
    poblacion     TEXT NOT NULL,
    fuente        TEXT NOT NULL
);
COMMENT ON TABLE hogares.dim_indicador IS 'Indicadores agregados con su fórmula. Decisión H3: los de la ENEMDU se calculan desde el microdato ponderando por fexp y se concilian con el tabulado oficial del INEC.';
COMMENT ON COLUMN hogares.dim_indicador.codigo IS 'Código estable del indicador (p. ej. POBREZA_INGRESOS_PCT).';
COMMENT ON COLUMN hogares.dim_indicador.nombre IS 'Nombre del indicador.';
COMMENT ON COLUMN hogares.dim_indicador.unidad IS 'Unidad del valor: pct (0–100), usd, n.';
COMMENT ON COLUMN hogares.dim_indicador.formula IS 'Fórmula de cálculo sobre el microdato o la fuente.';
COMMENT ON COLUMN hogares.dim_indicador.poblacion IS 'Población de referencia (denominador).';
COMMENT ON COLUMN hogares.dim_indicador.fuente IS 'Fuente de los datos.';
