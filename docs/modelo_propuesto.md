# Modelo de datos propuesto: dominio hogares

**Estado:** aprobado el 2026-11-30 con D1–D5 (decisiones H2–H7 en `docs/decisiones.md`) e **implementado** en `sql/02`–`sql/10`. Al final está lo que cambió respecto de la propuesta (§7).
Se basa en los perfiles reales de `docs/fuentes/` y cumple el contrato
(`../economia-ecuador-docs/contrato_integracion.md`).

## 1. Alcance de la primera fase

Siguiendo el orden de `dominios/hogares.md`, con lo que mostró el perfil:

| # | Fuente | Tabla de consumo | Estado del perfil |
|---|---|---|---|
| 1 | Proyecciones de población (hoja 3.4) | `fact_poblacion_anual` | listo |
| 2 | ENEMDU anual y diciembre | `fact_enemdu_persona`, `fact_enemdu_hogar`, `fact_indicador_periodo` | listo; falta conciliar con el boletín oficial |
| 3 | Remesas (BCE) | `fact_remesas_mes`, `fact_remesas_entidad_mes` | listo |
| 4 | Bonos y pensiones (MIES/MTDH) | `fact_transferencia_mes` | listo |
| 4 | Registro Social, hogares | `fact_registro_social_corte` | listo |
| 5 | Canasta (CFBC) | `fact_canasta_mes` | listo |
| 5 | SBU y componentes salariales (BCE IEM 4.2.2; fuente: Ministerio de Trabajo) | `fact_salario_mes` | listo: serie mensual 2002–2026, sin huecos y consistente entre ediciones |
| 5 | IPC base jul 2025 – jun 2026 | `dim_ccif`, `fact_ipc_ponderacion`, `fact_ipc_indice_mes`, `fact_ipc_incidencia_mes`, `fact_ipc_empalme` | listo: detalle por **producto × ciudad**; dueño por decidir (D3) |
| 6 | Censo 2022 | `fact_censo_canton` (agregado) | solo índice; falta la descarga de 692 MB (D5) |

## 2. Dimensiones

Las comunes se leen de `ref` y no se copian: `ref.dim_fecha`, `ref.dim_provincia`,
`ref.dim_canton`, `ref.dim_parroquia` y `ref.dim_actividad`.

| Tabla (`hogares.`) | Grano | Para qué |
|---|---|---|
| `dim_ubicacion_reportada` | fuente × código literal × nombre literal | Patrón E10/G12. Guarda lo que publicó la fuente, el `parroquia_id` o `canton_id` resuelto y un `estado_resolucion`: `RESUELTA`, `RESUELTA_POR_CORRESPONDENCIA` (código histórico con correspondencia en `ref.correspondencia_dpa`, p. ej. `140157`) o `CODIGO_SIN_EQUIVALENTE_DPA` (p. ej. `230200`). Los hechos apuntan aquí, **nunca con una llave NULL** |
| `dim_dominio_estadistico` | dominio | Dominios que no son DPA: Nacional, Urbano, Rural, Región Costa/Sierra, ciudades de la canasta y dominios ENEMDU. Una columna opcional `canton_id` para las ciudades |
| `dim_periodo_encuesta` | encuesta × base × periodo | `ENEMDU` × `ANUAL`/`DICIEMBRE`/`MENSUAL` × `202512`, con `version_fexp`, `flag_quiebre`, `fecha_publicacion` y `source_file` |
| `dim_indicador` | código | Catálogo de indicadores agregados: nombre, unidad (`_pct`, `_usd`, `_n`), fórmula documentada, fuente y población de referencia |
| `dim_categoria` | variable × código | Catálogos literales de la fuente: categorías del Registro Social (hoja `Catalogo 2026`), códigos ENEMDU (`condact`, `rama1`, `nnivins`…), grupos y subgrupos de la canasta |
| `dim_beneficio` | tipo de beneficio | Literal del MIES (6 hoy) |
| `dim_entidad_remesa` | tipo de entidad × nombre | Literal del BCE, sin RUC |
| `dim_ccif` | `version_ccif` × código | Árbol del IPC: CCIF 2018 de la base jul 2025 – jun 2026, con 13 divisiones, 43 grupos, 90 clases, 156 subclases y 348 productos, más la CCIF 1999 de la base 2014. Columnas: nivel, `codigo_padre`, descripción y las 4 marcas literales de la fuente (alimento, IVA, bien/servicio, combustible) |
| `puente_ccif_1999_2018` | código 1999 × código 2018 | Correspondencia publicada en el anexo de empalme (40 códigos cambian) |

**País:** `cod_pais` de remesas usa ISO 3166-1 numérico. macro (IED, comercio exterior)
va a necesitar la misma dimensión, así que propongo crearla en `ref`
(`ref.dim_pais`, en empresas-ecuador; ver §6). **Implementado (2026-12-16, `sql/13`):**
`dim_pais_reportado` (fuente × código literal) se resuelve contra `ref.dim_pais` por código
ISO numérico y `fact_remesas_mes.pais_reportado_id` apunta a ella. 209 de 211 códigos
resuelven directo; `736` SUDÁN resuelve por `ref.alias_codigo_pais` (ISO cambió su numérico a
729 en 2011; `sql/14`) y `689` KOSOVO queda `PAIS_SIN_CODIGO_ISO`, porque ISO no le asigna
código y `ref` es solo ISO 3166 (E12 de empresas-ecuador). Vista `vw_remesas_pais_mes`.

## 3. Hechos

Todas las tablas llevan `source_file` y `fecha_carga`. Las que la fuente revisa llevan
también `estado_cifra` y `fecha_publicacion`.

| Tabla | Grano | Medidas | Notas |
|---|---|---|---|
| `fact_poblacion_anual` | `canton_id` × `fecha_id` (31-dic) × sexo × edad simple × área | `poblacion_n` | `tipo_cifra` (ESTIMACION hasta 2022, PROYECCION desde 2023) y `revision` = `2024`. Referencia al 30 de junio, anotada en el `COMMENT` |
| `fact_enemdu_persona` | `periodo_encuesta_id` × `id_persona` | ingresos (`ingreso_laboral_usd`, `ingreso_per_capita_usd`) y `fexp` | **Microdato.** Columnas tipadas: área, `ubicacion_id`, sexo, edad, nivel de instrucción, `condact`, `empleo`, `desempleo`, `secemp`, `rama1`, `grupo1`, `actividad_id` (de `p40`), pobreza y pobreza extrema. El resto de la fila queda en staging |
| `fact_enemdu_hogar` | `periodo_encuesta_id` × `id_hogar` | `fexp` | Vivienda y hogar, con las variables de vivienda tipadas |
| `fact_indicador_periodo` | `periodo_encuesta_id` × `dominio_id` × `indicador_id` | `valor`, `error_estandar` (si existe), `n_muestral` | **Agregado oficial.** El consumo y el LLM leen esto, no el microdato (D2) |
| `fact_remesas_mes` | `fecha_id` × `ubicacion_id` × país × transacción × tipo de entidad × sector | `monto_usd`, `giros_n` | Grano único verificado (234.453 filas, 0 duplicados) |
| `fact_remesas_entidad_mes` | `fecha_id` × transacción × `entidad_remesa_id` | `monto_usd`, `giros_n` | — |
| `fact_transferencia_mes` | `fecha_id` × `ubicacion_id` × beneficio × sexo × edad × área × etnia × tipo de discapacidad | `beneficiarios_n` | Agregado al cargar (1,58 M filas → unas 410 mil). **Sin monto: la fuente no lo publica** (D4) |
| `fact_registro_social_corte` | `fecha_id` (corte) × `ubicacion_id` × área × 23 categorías × decil × tipo de pobreza | `hogares_n`, `nucleos_n`, `personas_n` | Cubo tal como lo publica la URS (2,8 M filas). Las categorías van como código literal + `dim_categoria` |
| `fact_canasta_mes` | `fecha_id` × `dominio_id` × nivel × código del rubro × `version_canasta` | `costo_usd` | `version_canasta` = `CFB 1982` o `CFBC 2026`: no son comparables desde julio de 2026 |
| `fact_salario_mes` | `fecha_id` (fin de mes) | `sbu_usd` (Remuneraciones Unificadas), `decimo_tercero_usd`, `decimo_cuarto_usd`, `total_usd` | Es un hecho porque el valor cambia cada año; se guarda con el grano mensual del BCE. Columnas: `registro_oficial` (la nota del cuadro), `en_proceso_unificacion` (2002–2006) y `edicion_iem`. Cada año se toma de la edición más reciente que lo contiene. **El salario real del BCE no se guarda**: depende de la base del IPC de cada edición. Se recalcula en `vw_salario_real_mes` con `fact_ipc_indice_mes` |
| `fact_ipc_ponderacion` | `base_ipc` × `dominio_id` × `ccif_id` | `ponderacion` (fracción 0–1) | Estructura de la canasta: 12 dominios × 650 códigos. Se carga una vez por base |
| `fact_ipc_indice_mes` | `fecha_id` × `dominio_id` × `ccif_id` × `base_ipc` × `serie` | `indice` | **Detalle por producto y ciudad** desde jul-2026 (DECON_02). `serie` = `MENSUAL` (índice vigente), `EMPALMADA` (2005–jun 2026, hasta clase) o `GENERAL_HISTORICA` (nacional desde 1969). Las variaciones mensual, anual y acumulada se calculan en una vista, no se guardan dos veces |
| `fact_ipc_incidencia_mes` | `fecha_id` × división CCIF | `incidencia_pct` | Nacional (DECON_03) |
| `fact_ipc_empalme` | `ccif_id` (1999→2018) × `dominio_id` | `coeficiente` | Coeficientes con los que el INEC enlazó la base 2014; sirven para reconstruir o auditar el empalme |
| `fact_censo_canton` | `canton_id` × `indicador_id` | `valor` | Agregados del censo (D5) |

### Vistas de consumo

- `vw_poblacion_canton_anio`: población total por cantón y año. Es el denominador de todo lo per cápita.
- `vw_remesas_canton_mes`: remesas por cantón y mes, sumando las parroquias urbanas a su cabecera, para cruzar con `marts` de bancos y con `empresas`.
- `vw_transferencias_canton_mes` y `vw_remesas_per_capita_canton`.
- `vw_indicador_vigente`: el último dato publicado de cada indicador y dominio.

## 4. Reglas de calidad (además de las mínimas del contrato §5)

| Código | Regla | Severidad |
|---|---|---|
| `POB_K1` | Grano único de `fact_poblacion_anual` | ERROR |
| `POB_C1` | La suma de cantones conciliada con el total nacional de la hoja, con tolerancia por redondeo | WARN |
| `ENE_K1` | `id_persona` único por periodo; toda persona tiene hogar | ERROR |
| `ENE_F1` | `fexp` > 0 y no nulo | ERROR |
| `ENE_F2` | La suma de `fexp` de la base está a ±6% de la proyección de población del año (son proyecciones distintas) | WARN |
| `ENE_C1` | Pobreza calculada contra el tabulado oficial del INEC, ±0,1 puntos | WARN |
| `REM_K1` | Grano único; monto ≥ 0 | ERROR |
| `REM_C1` | El total mensual recibido no varía más de ±30% frente al mes anterior | WARN |
| `MIE_D1` | `TIPOBENEFICIO` dentro de `dim_beneficio`; uno nuevo se registra y se avisa | WARN |
| `URS_K1` | El cubo no tiene duplicados en sus dimensiones | ERROR |
| `CAN_D1` | Nivel en {General, Grupo, Subgrupo} y código del rubro en `dim_categoria` | ERROR |
| `SAL_K1` | Un solo `sbu_usd` por año, y las ediciones que se superponen coinciden | ERROR |
| `SAL_F1` | Todos los meses desde 2002 hasta el último publicado están presentes | ERROR |
| `SAL_R1` | Desde 2009, cada año tiene su `registro_oficial`; por ahora faltan 2017 y 2023 | WARN |
| `IPC_P1` | La ponderación de los productos de cada dominio suma 1 ± 1e-6 | ERROR |
| `IPC_C1` | El índice general recalculado desde los productos (Σ ponderación × índice) iguala al publicado, ± 0,01, y coincide con `IPC_comprueba_calculo` | WARN |
| `IPC_R1` | Un valor histórico que cambia entre publicaciones queda registrado como revisión (CDC) | WARN |
| `GEO_R1` | El % de ubicaciones con estado distinto de `RESUELTA` no sube más de 0,5 puntos por corrida | WARN |

## 5. Decisiones abiertas (necesito tu respuesta)

- **D1. Microdato ENEMDU en el esquema de consumo.** Propuesta: `fact_enemdu_persona` y `fact_enemdu_hogar` en `hogares`, para cortes propios del analista. El LLM solo ve los agregados, vía `llm.*`. La alternativa es dejar el microdato en `staging_hogares` y publicar solo agregados.
- **D2. De dónde sale el agregado oficial.** Propuesta: para la primera fase, calcularlo desde el microdato con fórmula documentada en `dim_indicador` (ponderar por `fexp`) y conciliarlo con los tabulados oficiales como WARN (`ENE_C1`). En una fase 2, cargar los tabulados del INEC como fuente propia.
- **D3. Dueño del IPC.** Lo usan todos los dominios como deflactor. Propuesta: lo carga **hogares**, porque son precios al consumidor y ya usamos la misma página del INEC para la canasta, y macro lo lee desde `hogares.fact_ipc_indice_mes`. El nivel más fino que publica el INEC es producto × ciudad: los precios por establecimiento no son públicos (ANDA no tiene microdato del IPC). La alternativa es esperar a macro. Si apruebas, agrego una decisión global G13 en `economia-ecuador-docs`.
- **D4. Monto de las transferencias.** El MIES no publica cuánto recibe cada beneficiario. Propuesta: no crear la columna (G7). Si se necesita un monto estimado, iría como semilla con el valor oficial de cada bono y su acuerdo, en una vista aparte llamada "estimado".
- **D5. Censo 2022.** Propuesta: descargar el zip de 692 MB, leerlo por bloques y guardar solo agregados por cantón. ¿Apruebas la descarga y el enfoque de agregados en lugar del microdato?

## 6. Pedidos a empresas-ecuador (para `ref`)

| Pedido | Detalle | Fuentes afectadas |
|---|---|---|
| Correspondencias de 8 códigos de parroquia | **Atendido (2026-12-05):** `ref.correspondencia_dpa` (empresas-ecuador, E13) resuelve `011551` → `010852`, `140157` → `141350`, `170202` → `170250`, `170203` → `170257` y `220254` → `220202`. `100300`, `130400` y `230200` no figuran como parroquia en ningún clasificador del INEC 2015–2026 y siguen `CODIGO_SIN_EQUIVALENTE_DPA` | remesas, MIES, Registro Social, ENEMDU anual |
| `ref.dim_fecha` desde 1969 | **Atendido:** empieza en 1927 (pedido de banco_central). El IPC general desde 1969 y la canasta desde 1982 ya están en consumo | IPC, canasta |
| `ref.dim_pais` + `ref.alias_pais` | **Atendido; hogares lo usa desde `sql/13`.** Pedido conjunto, enviado por banco_central: ISO 3166-1 numérico y alfa-3 y nombre en español. Los alias resuelven los nombres en español del BCE (IED por país). Las regiones no entran en `ref`: quedan en la `dim_pais_reportado` de banco_central | remesas (hogares), IED (banco_central) |

Un código sin equivalente se carga con `estado_resolucion = CODIGO_SIN_EQUIVALENTE_DPA`.
No se pierden y no van a cuarentena, porque el código es literal de la fuente y válido en
su propio contexto.

## 7. Implementación: cambios respecto de la propuesta

- **SBU:** `fact_salario_mes`, con grano mensual, sale del BCE (IEM 4.2.2); reemplaza a la `fact_salario_basico_anual` con semilla (H7). El Registro Oficial se asigna al año por la marca de la nota en la celda del mes o del valor; si no hay marca, por la fecha.
- **Censo:** en lugar de `fact_censo_canton` con indicadores con nombre, `fact_censo_canton_variable` guarda conteos por cantón × área × variable × código literal. El zip no trae diccionario, y nombrar un código sin respaldo iría contra G7. Los indicadores (NBI, déficit habitacional, analfabetismo y emigrantes por país) son vistas por cantón desde `sql/17`.
- **ENEMDU persona:** las variables principales van tipadas en la tabla de hechos; las demás quedan en el archivo original (`data/raw`), no en staging. La vivienda y el hogar guardan sus variables literales en `variables` (JSONB). `clase_ciiu` es un atributo (no FK) y se une a `ref` en `vw_enemdu_persona_actividad`, porque quien no trabaja no tiene actividad (G12). `ingrl = 999999` (no informa) queda NULL con su marca.
- **ENEMDU indicadores:** Nacional, Urbano y Rural, en SQL (`fuentes/inec_enemdu/refresco.sql`), Gini incluido. `ENE_C1` (conciliación con el tabulado oficial) queda para la fase 2.
- **IPC:** `dim_ccif` contiene solo la CCIF 2018; los códigos de 1999 están en `puente_ccif_1999_2018`. Las incidencias y los coeficientes de empalme se escriben directo en su hecho (tablas chicas que se reemplazan). No se cargó DECON_04.
- **Canasta:** las versiones CFB 1982 y CFBC 2026 conviven en la misma tabla de hechos, distinguidas por `version_canasta`. El total nacional del mes se toma del cuadro por dominio.
- **Ubicaciones históricas:** `sql/11` agrega el estado `RESUELTA_POR_CORRESPONDENCIA` y re-resuelve lo cargado con `ref.correspondencia_dpa`; `nucleo/geografia.py` la usa en cada carga. La fila apunta a la parroquia y al cantón **vigentes**: `011551` pasa de Camilo Ponce Enríquez a Santa Isabel (0108) y `140157` de Morona al cantón 1413 (`cambia_canton` en ref). `170202` → `170250` es la cabecera a la que pertenecía, no un territorio idéntico.
- **Calidad:** la regla `SAL_K1` tolera 0,01 USD, porque la IEM publica el SBU de 2004 como 135,62604 y 135,63 (`sql/07`).

### Validaciones contra la fuente

| Control | Resultado |
|---|---|
| Índice general del IPC recalculado desde 348 productos (`IPC_C1`) | igual al publicado |
| SBU real de oct-2026 con el IPC de hogares | 474,98 USD, igual al "salario real" del cuadro 4.2.2 del BCE |
| Población censada 2022 | 16.938.986, igual a la cifra oficial |
| Remesas: total por entidad frente a total por parroquia (`REM_C2`) | coinciden |
| Población expandida de la ENEMDU 2025 frente a la proyección del INEC (`ENE_F2`, WARN) | +4%: conciliada, son proyecciones distintas (`docs/fuentes/inec_enemdu.md`) |
