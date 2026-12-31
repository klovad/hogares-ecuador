# INEC: ENEMDU (anual y diciembre)

Perfil del 2026-11-30.

| Base | URL (`ecuadorencifras.gob.ec/documentos/web-inec/...`) | Tamaño | Contenido |
|---|---|---|---|
| Anual 2025 | `EMPLEO/2025/anual/2_BDD_DATOS_ABIERTOS_ENEMDU_2025_CSV.zip` (`Last-Modified` 27-feb-2026) | 13,9 MB zip / 152 MB | personas (334.786 filas × 139 columnas), vivienda-hogar (104.738 × 35), diccionarios y metadatos en xlsx |
| Diciembre 2025 | `POBREZA/2025/Diciembre/Bases_de_Datos_ENEMDU_diciembre_2025.zip` (8-ene-2026) | 6,6 MB | un zip SPSS y un zip CSV: persona (27.808 × 144), vivienda-hogar, **consumidor** (bienes del hogar) y metadatos en ODS |

## Formato

- UTF-8 con BOM, separador `;`, coma decimal y CRLF. Los vacíos vienen como un espacio (`" "`).
- **Ceros a la izquierda perdidos** en la base anual: `prov` (`9`), `ciudad` (de 5 o 6 dígitos) y `p40` (CIIU de 3 o 4 dígitos). En la base de diciembre, `ciudad` sí viene con 6 dígitos.
- `ciudad` es el **código de parroquia DPA** (por ejemplo `010150`). Se completa a 6 dígitos con ceros:
  - en diciembre resuelve el 100% contra `ref`;
  - en la anual, el 99,83%. No resuelven `140157` y `230200`.
- `p40` es la clase CIIU 4.0 de 4 dígitos, **sin la letra de sección**. Completada a 4 dígitos, el 100% coincide con una clase de `ref.dim_actividad`. La letra sale de la jerarquía de `ref` (regla de derivación documentada).

## Grano y llaves

- `id_persona` es único en cada base. `id_hogar` e `id_vivienda` enlazan con la base vivienda-hogar; ninguna persona queda sin hogar.
- **La base anual junta 12 submuestras mensuales**, de 202501 a 202512 (unas 28 mil personas por mes). La suma de su `fexp` es 18.855.042, es decir, la población del año completo; la de cada mes es solo una parte (entre 1,4 y 1,9 M).
- La base de diciembre tiene su propio `fexp`, que suma 18.983.704: es la que el INEC usa para pobreza (corte semestral).

## Variables derivadas que publica el INEC

| Variable | Valores |
|---|---|
| `condact` | 0 a 9 |
| `empleo`, `desempleo` | 1 o vacío |
| `secemp` | 1 a 4 |
| `rama1`, `grupo1` | 21 ramas y 10 grupos de ocupación |
| `pobreza`, `epobreza` | 0, 1 o vacío (2.134 vacíos) |
| `ingpc`, `ingrl` | ingreso per cápita e ingreso laboral |
| `nnivins` | nivel de instrucción |
| `dominio` | dominio geográfico (solo en la base anual) |

## Cálculo de control

Pobreza ponderada por `fexp`:

| Base | Pobreza | Pobreza extrema | Urbana | Rural |
|---|---|---|---|---|
| Diciembre 2025 | 21,37% | 8,33% | 13,81% | 37,58% |
| Anual 2025 | 21,78% | 6,83% | — | — |

⚠️ **Conciliar con el boletín oficial de diciembre de 2025** antes de publicar el agregado. Los tabulados oficiales de pobreza (`/pobreza-por-ingresos/`) quedan por perfilar.

## Trampas

1. El `fexp` anual no sirve para cortes mensuales: cada submuestra mensual expande solo a una parte de la población.
2. Las rutas mensuales de 2026 (junio a septiembre) dan 404 (`dominios/hogares.md`).
3. Quiebre de septiembre de 2020 a mayo de 2021 y re-expansión al Censo 2022: se manejan con `flag_quiebre` y `version_fexp`.

## Por qué la ENEMDU expande a más población que la proyección (`ENE_F2`, 2026-12-25)

**Diagnóstico:** el INEC sigue calibrando los factores con una proyección anterior al Censo 2022, no con la revisión 2024 que carga este repo. No es un error de carga.

| Evidencia | Dato |
|---|---|
| Metas de calibración de diciembre de 2025 (Diseño Muestral ENEMDU, anexo 1: área × sexo × menor o mayor de 15 años) | las 8 celdas suman 18.983.704, igual a la suma de `fexp` |
| Metas de otras ediciones | jun-2021: 17.816.276; ene-2022: 17.958.067; jul-2022: 18.080.680; may-2026: 19.091.602 |
| Revisión 2024 (a mitad de año) | 2021: 17.614.396; 2022: 17.715.301; 2025: 18.103.660; 2026: 18.243.816 |

- La serie de metas crece sin saltos (unas 22 mil personas por mes) desde antes de publicarse el censo hasta mayo de 2026: no hubo cambio de proyección.
- El INEC no nombra la proyección. Tampoco coincide con la publicada con base en el Censo 2010 (2010–2020: 17.510.643 en 2020): esa crecía unas 243 mil personas por año y de 2020 a jun-2021 las metas suben unas 306 mil.
- La diferencia no es pareja. En diciembre de 2025, frente a la revisión 2024: menores de 15 urbanos, +24% (hombres) y +37% (mujeres); mayores de 15 rurales, −16% y −17%. **Los conteos absolutos de la ENEMDU no se dividen para `vw_poblacion_canton_anio`**; las tasas se calculan dentro de la propia encuesta.
- El anexo 1 de la ENEMDU **anual** 2025 suma 18.600.312 (área y sexo), no los 18.855.042 del archivo. La diferencia es de casi un año de crecimiento: el anexo parece ser el de 2024, así que no sirve de control.

Prueba de sensibilidad (exploratoria, no se publica): reponderar las 8 celdas a la revisión 2024.

| Base | Pobreza | Pobreza extrema | Desempleo |
|---|---|---|---|
| Anual 2025 | 21,78% → 22,07% | 6,83% → 7,13% | 3,57% → 3,44% |
| Diciembre 2025 | 21,37% → 21,96% | 8,33% → 8,81% | 2,61% → 2,51% |

**Aplicado (2026-12-29, `sql/16`):** la tolerancia de `ENE_F2` pasa de ±3% a ±6%, su descripción dice que son proyecciones distintas y los comentarios de `fexp` llevan la advertencia. En 2025 la diferencia es de +4,15% (anual) y +4,86% (diciembre). Si el INEC recalibra con la revisión 2024, habrá un quiebre de serie: marcarlo con `flag_quiebre`.
