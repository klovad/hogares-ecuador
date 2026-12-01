# INEC: Canasta Familiar Básica de Consumo (CFBC)

- **URL:** `ecuadorencifras.gob.ec/documentos/web-inec/Inflacion/canastas/{AAAA}/{mes}/Tabulados_CFBC_CSV.zip`, con el mes en minúscula y en español.
  - Septiembre de 2026: 200, publicado el 6-oct-2026.
  - **Octubre de 2026: 404** el 2026-11-30. O todavía no está publicado o cambió la ruta. Hay que descubrirla desde la página `/canasta-familiar-basica-de-consumo-cfbc/`.
- **Perfil:** septiembre de 2026, archivos en `data/raw/canasta/2026-09/`.
- **Formato:** CSV de **reporte**, no tabular. UTF-8 con BOM, separador `,`, todo entre comillas, con títulos, encabezados en varias filas y notas al pie.

| Archivo | Contenido |
|---|---|
| `1.Costo_serie.csv` | serie nacional del costo de la canasta e ingreso familiar (56 filas) |
| `2.Costo_dominios.csv` | costo por **nivel** (General, Grupo, Subgrupo) × código (`0`, `01`, `0101`…) × **dominio**: 10 ciudades (Guayaquil, Esmeraldas, Machala, Manta, Santo Domingo, Quito, Loja, Cuenca, Ambato…), Región Costa, Región Sierra y Nacional |
| `Contenido.csv` | índice y responsables |

## Hallazgos

- **Quiebre de serie:** según la nota del cuadro 1, la CFBC 2026 reemplaza a la Canasta Familiar Básica (CFB) de 1982 y la serie **no es comparable desde julio de 2026**. El modelo tiene que llevar la versión de la canasta (`CFB 1982` o `CFBC 2026`).
- **Valores con hasta 17 decimales** (por ejemplo `845.94539713020265`). Usan **punto** decimal, a diferencia de las otras fuentes del INEC.
- La clasificación de grupos y subgrupos es **propia de la canasta**, según la nota del cuadro. No es la CCIF del IPC.
- Las ciudades se resuelven a cantón (Guayaquil → `0901`) con `ref.alias_geografia`. Región y Nacional son dominios que no corresponden a un código DPA.
