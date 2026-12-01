# Decisiones de diseño (hogares-ecuador)

Las decisiones de todo el ecosistema están en `../economia-ecuador-docs/decisiones_globales.md`
(G1–G12), y las llaves y convenciones en `../economia-ecuador-docs/contrato_integracion.md`.
Aquí van solo las propias de este repo.

## H1. Misma base, esquemas propios, `ref` de solo lectura

**Decisión (2026-11-30):** este repo no crea base ni rol. Usa `benchmark_cartera_depositos`
con el rol `bp_etl` y crea solo `meta_hogares`, `staging_hogares` y `hogares` (G2, G4, G11).
`ref` es de empresas-ecuador (G3): se lee y nunca se escribe. Un test lo verifica sobre
`sql/`. `marts_lectura` ve solo `hogares`.

## H2. Microdato ENEMDU en el esquema de consumo (D1)

**Decisión (2026-11-30, aprobada):** `fact_enemdu_persona` y `fact_enemdu_hogar` van en
`hogares` para que el analista haga sus propios cortes. El futuro LLM solo ve agregados
(`fact_indicador_periodo`) mediante vistas `llm.*`; nunca el microdato.

## H3. El agregado oficial se calcula desde el microdato (D2)

**Decisión (2026-11-30, aprobada):** en la fase 1, `fact_indicador_periodo` se calcula
desde el microdato con la fórmula documentada en `dim_indicador` (ponderada por `fexp`) y
se concilia contra los tabulados oficiales del INEC como WARN (`ENE_C1`). En la fase 2 los
tabulados se cargan como fuente propia.

## H4. Hogares es dueño del IPC (D3, G13)

**Decisión (2026-11-30, aprobada):** el IPC del INEC lo carga este repo
(`hogares.fact_ipc_indice_mes`, base julio 2025 – junio 2026 = 100, con el detalle por
producto y ciudad). Los demás dominios lo leen y no cargan otro IPC. Es la decisión
global G13.

## H5. Transferencias sin monto (D4)

**Decisión (2026-11-30, aprobada):** el MIES/MTDH no publica cuánto recibe cada
beneficiario, así que `fact_transferencia_mes` solo tiene `beneficiarios_n` (G7). Si
alguna vez se necesita un monto, irá en una vista aparte, marcada como estimado, con el
valor oficial de cada bono y el acuerdo que lo fija.

## H6. Censo 2022: agregados por cantón (D5)

**Decisión (2026-11-30, aprobada):** se descarga la base cantonal (692 MB), se lee por
bloques y se guardan agregados por cantón en `fact_censo_canton`, no el microdato de
4,3 GB.

## H7. El SBU sale del BCE y es un hecho mensual

**Decisión (2026-11-30):** el SBU y los componentes salariales se toman de la IEM del BCE,
cuadro 4.2.2, que declara como fuente al Ministerio de Trabajo. No se usa prensa. Van en
`fact_salario_mes` (el valor cambia cada año, así que no es una dimensión). El salario real
se recalcula con el IPC de H4, porque el del BCE depende de la base de cada edición.
