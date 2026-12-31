# INEC: Censo de Población y Vivienda 2022 (base cantonal)

- **URL:** `ecuadorencifras.gob.ec/documentos/web-inec/bd-censo/cantonal/BDD_CPV2022_CANT_CSV.zip`
  - 692 MB comprimido, `Last-Modified` 6-nov-2025.
  - Descargado y cargado como conteos por cantón (decisión H6, `sql/10`).

| Archivo | Sin comprimir | Primeras columnas |
|---|---|---|
| `CPV_2022_Población_Canton.csv` | **4,30 GB** | `I01;I02;I10;INH;P00…P37;AUR;CANTON;ID_VIV;ID_HOG;ID_PER;GEDAD;…;CONDACT;GRUPO1;RAMA1;NBI;…` |
| `CPV_2022_Hogar_Canton.csv` | 653 MB | `…;H01…H15;AUR;CANTON;ID_VIV;ID_HOG;…;NBI;TIPO_HOGAR;IMP_VOPA` |
| `CPV_2022_Vivienda_Canton.csv` | 521 MB | `I01;I02;I10;D01;V01…V17;AUR;CANTON;ID_VIV;TOTFALL;TOTEMI;TOTPER;…;DEF_HAB;IMP_VOPA` |
| `CPV_2022_Emigracion_Canton.csv` | 10,9 MB | `…;E00…E04;AUR;CANTON;ID_VIV;ID_HOG;ID_EMI` |
| `CPV_2022_Mortalidad_Canton.csv` | 21,6 MB | `…;M00…M06;AUR;CANTON;ID_VIV;ID_HOG;ID_FALL` |

## Hallazgos y propuesta

- La geografía de la base cantonal llega hasta **cantón** (`CANTON`, más `I01`/`I02` provincia y cantón). Para llegar a parroquia hay que usar la base de manzana y localidad (`.../manzana/BDD_CPV2022_MANLOC_CSV.zip`), que todavía no está perfilada.
- La base de personas pesa 4,3 GB. No conviene subir el microdato completo a Postgres para el uso previsto. Propuesta: **leerla por bloques y guardar agregados por cantón** (población, hogares, NBI, déficit habitacional, emigración, tasa de actividad), con el diccionario oficial.
- Antes de escribir la DDL falta descargar el zip y perfilar los valores. Esa descarga de 692 MB necesita tu visto bueno.

## Diccionario oficial (perfil del 2026-12-25)

- **URL:** `ecuadorencifras.gob.ec/documentos/web-inec/dicc-censo/2022/DICCIONARIO_BDD_CANTON.xlsx` (152 KB; hay otros para sector y para manzana). Una hoja por tabla: vivienda, hogar, mortalidad, emigración y población; 209 filas de variables en total.
- **Formato:** las categorías de cada variable vienen en una sola celda, una por línea (`1 Pobres`, `2 No pobres`).
- **Cobertura:** las 22 variables cargadas están en el diccionario y ningún código categórico queda sin descripción.

| Tipo | Variables | Tratamiento |
|---|---|---|
| Categóricas (17) | P02, GEDAD, ETAEDAD, NBI (hogar y persona), CONDACT, RAMA1, GRUPO1, ANALF, P11R, TIPO_HOGAR, H01R, HAC, V01, V0201R, DEF_HAB, E02, M04 | una fila por código en `dim_categoria` |
| Numéricas (3) | P03 (edad), M03 (edad al fallecer), E01 (año de salida) | solo los códigos especiales: `0` = menores de 1 año, `999` y `9999` = se ignora |
| País (1) | E04 | catálogo aparte: hoja `PAÍSES` del anexo de clasificadores del censo (237 códigos). Cubre los 165 países usados; `999999` = se ignora |

- **Vacíos:** el diccionario no los describe. No se les inventa categoría.
- **Control:** los pobres por NBI de `fact_censo_canton_variable` suman 6.713.750 (39,8%), igual al documento oficial de NBI del INEC (`Censo2022/Documento_NBI_24.09.25.pdf`). También coincide el rural, 3.828.627, y el urbano, 2.885.123.

**Cargado (2026-12-29, `sql/16`)** en `dim_categoria` con `fuente = 'inec_censo'`, variable y descripción literales: 123 categorías del diccionario y 238 códigos de país (con `999999`). NBI se repite en hogar y persona con las mismas categorías.

- **Países:** `censoecuador.gob.ec/wp-content/uploads/2024/03/6.-ANEXO_CLASIFICADORES_NOMENCLATURAS.xlsx` (302 KB), hoja `PAÍSES`.
- **Lectura estricta:** si una línea no tiene la forma `código descripción`, o un código tiene dos descripciones, la carga se detiene.
- **Regla `CEN_D1` (WARN):** todo código categórico del censo existe en `dim_categoria`.

**Pendiente:**

1. Vistas por cantón de NBI, déficit habitacional y analfabetismo, con su denominador (excluyen los vacíos). NBI queda validada contra el INEC; las otras dos deben contrastarse antes de publicarse.
2. Enlace de E04 con `ref.dim_pais`: los 3 últimos dígitos son el código de Naciones Unidas, según el propio anexo, y coinciden con el código ISO en 157 de 165. Falta documentar los otros 8.
