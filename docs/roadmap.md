# Hoja de ruta

Alcance: personas y hogares. Lo global está en `../economia-ecuador-docs/`.

## Fase 0: esqueleto

- [x] Esqueleto desde empresas-ecuador: `uv`, ruff, pytest, CLI y `nucleo/` (2026-11-30).
- [x] `sql/01` y `sql/02`: esquemas, cuarentena y dimensiones comunes (`dim_ubicacion_reportada`, `dim_dominio_estadistico`, `dim_categoria`, `dim_indicador`).
- [x] Tests: ninguna migración escribe en `ref` ni en los esquemas de bancos; todo `hogares` tiene `COMMENT`; ninguna regla ERROR falla (integración).
- [x] CI (lint + test) en GitHub Actions (2026-12-24).
- [ ] Corrida programada (`scripts/actualizar.ps1`), como en empresas-ecuador.

## Fase 1: fuentes P1 (2026-11-30)

- [x] Perfil de cada fuente (`docs/fuentes/`) y modelo aprobado con D1–D5 (decisiones H2–H7).
- [x] Proyecciones de población, remesas, MIES, Registro Social, salarios (IEM), canasta, IPC, ENEMDU anual y diciembre, censo 2022 (`sql/03`–`sql/10`).
- [ ] **Pedidos a empresas-ecuador para `ref`** (ver `docs/modelo_propuesto.md` §6):
  - [x] correspondencias de parroquia: `ref.correspondencia_dpa` resuelve 5 de los 8 códigos (`sql/11`, 2026-12-05). `100300`, `130400` y `230200` (ENEMDU) no son parroquias en ningún clasificador del INEC: siguen sin equivalente hasta que la documentación de la ENEMDU diga qué son;
  - [x] `ref.dim_fecha` desde 1927 (pedido de banco_central): el IPC general 1969–1999 ya está en `fact_ipc_indice_mes` (2026-12-16, `sql/12`);
  - [x] canasta 1982–1999 en consumo (`sql/15`, 2026-12-25): viene en dólares corrientes, convertida por el INEC con el tipo de cambio de cada mes (`docs/fuentes/inec_canasta.md`);
  - [ ] canasta: averiguar con el INEC el salto de −17,6% entre junio y julio de 2000;
  - [x] remesas por país enlazadas a `ref.dim_pais` (`sql/13` y `sql/14`, 2026-12-16): 736 SUDÁN por `ref.alias_codigo_pais`; 689 KOSOVO queda `PAIS_SIN_CODIGO_ISO`.
- [x] Conciliar `ENE_F2` (2026-12-29, `sql/16`): la ENEMDU se expande con una proyección anterior al Censo 2022; tolerancia de ±6%.
- [x] Diccionario oficial del censo 2022 → `dim_categoria` (fuente `inec_censo`; 2026-12-29, `sql/16`).
- [x] Vistas del censo por cantón: NBI, déficit habitacional, analfabetismo y emigrantes por país (2026-12-31, `sql/17`).
- [ ] MIES: cargar los meses anteriores (bajar `PRIMER_ANIO`; unos 277 MB por mes).

## Fase 2

- [ ] Tabulados oficiales de pobreza y empleo del INEC como fuente propia, y la regla `ENE_C1` (decisión H3).
- [ ] IPC: indicadores descriptivos (DECON_04: alimentos, IVA, bienes/servicios, combustibles).
- [ ] ENEMDU mensual (tolerando meses faltantes), ENIGHUR, afiliados IESS, nacidos vivos y defunciones.
- [ ] Registro Social: personas y núcleos.
- [ ] Remesas anteriores a 2025 (buscar la serie histórica del BCE).
