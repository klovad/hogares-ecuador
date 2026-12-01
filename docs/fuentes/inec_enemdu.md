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
