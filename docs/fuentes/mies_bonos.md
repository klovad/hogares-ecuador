# MIES / MTDH: bonos y pensiones

- **CKAN:** paquetes trimestrales de la organización `ministerio-de-inclusion-economica-y-social`.
  - Último: `mtdh-datos-abiertos-tercer-trimestre-2026-bonos-y-pensiones` (modificado el 29-oct-2026), con 3 CSV mensuales de unos 277 MB, un diccionario (DD) y metadatos (PM) en ODS.
  - El prefijo del archivo cambia con el nombre del ministerio: `MIES_` hasta el segundo trimestre de 2026, `MTDH_` desde el tercero. El slug del paquete también cambia (`mdh-…`, `mtdh-…`). Hay que **descubrir los archivos por la API de CKAN** (`package_search` en la organización), no armar las URLs.
- **Perfil:** septiembre de 2026, 1.578.019 filas; archivo en `data/raw/mies/2026-09/`.
- **Formato:** UTF-8 con BOM, separador `;`, CRLF.

## Columnas

| Columna | Valores |
|---|---|
| `zonas_plani`, `distritomies` | 9 zonas y 40 distritos administrativos del MIES |
| `idprov17`, `idcant17`, `idparr17` + nombres | DPA **sin ceros a la izquierda** (`10851`, que completado es `010851`) |
| `AREA_VIE` | URBANO, RURAL |
| `TIPOBENEFICIO` | 6 tipos: BONO DE DESARROLLO HUMANO (619 mil), BDH CON COMPONENTE VARIABLE (367 mil), PENSION MIS MEJORES AÑOS (304 mil), BONO 1000 DIAS (165 mil), PENSION TODA UNA VIDA (73 mil), BONO JOAQUIN GALLEGOS LARA (50 mil) |
| `edad` | 0 a 121; 3.383 vacíos |
| `SEXO_BENEFICIARIO` | MUJER, HOMBRE, "No consta en el Registro Civil" (3.383) |
| `TIPO_DISCA_CONA`, `porcentaje` | tipo y porcentaje de discapacidad; vacío en el 90% |
| `etnia` | 9 valores, incluido "No aplica" |

## Hallazgos

- **No hay identificador ni monto.** Cada fila es un beneficiario anónimo y el archivo no dice cuánto recibe. No se puede derivar el monto sin una tabla externa de valores por bono.
- **El grano no es único:** 1.167.313 filas son idénticas a otra. Se carga **agregado**:
  - con todas las columnas, quedan 410.706 combinaciones con `beneficiarios_n`;
  - por parroquia × beneficio × sexo × área, 14.648.
- **Geografía:**
  - el 99,993% resuelve contra `ref`;
  - no resuelven `140157` (66 filas), `170202` (24), `170203` (23) y `011551` (3).
- **Parroquias urbanas agregadas en la cabecera:** Guayaquil viene como `090150`, sin `090112`. Es un nivel distinto al de remesas.
