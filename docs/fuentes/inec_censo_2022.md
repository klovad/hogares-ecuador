# INEC: Censo de Población y Vivienda 2022 (base cantonal)

- **URL:** `ecuadorencifras.gob.ec/documentos/web-inec/bd-censo/cantonal/BDD_CPV2022_CANT_CSV.zip`
  - 692 MB comprimido, `Last-Modified` 6-nov-2025.
  - **No se descargó.** El índice del zip se leyó a distancia, con peticiones Range al directorio central, el 2026-11-30.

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
