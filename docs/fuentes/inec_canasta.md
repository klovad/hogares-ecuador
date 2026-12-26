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

- **Moneda de 1982–1999 (verificado el 2026-12-25):** dólares corrientes. Lo declaran el título del cuadro 1 y la metodología de 2026 (§4.10), que no documentan la tasa de conversión.
  - El CSV trae hasta 17 decimales: buscando la cotización (con dos decimales) que devuelve un monto entero en sucres se recupera la tasa. De 1997 a junio de 2000 es coherente con las cotizaciones de fin de mes del BCE (IEM, cuadro 3.4.3) y parece un promedio mensual: ene-1999, 7.124,28 (BCE 7.210) → 2.512.250 sucres; feb-2000, 25.000 → 4.915.933.
  - De jun-1993 a 1999 el resultado es firme. De oct-1990 a ago-1992 no aparece una tasa exacta, pero los valores son coherentes con el IPC. De 1982 a 1989 hay 11 meses sueltos que parecen mezclar dólar oficial y libre; nov-1982 (401,57) es el más dudoso.
  - En 1999 la canasta baja 38% en dólares y sube 59% en sucres (enero a diciembre): las variaciones en dólares anteriores a 2000 no miden inflación.
- **Posible quiebre en julio de 2000:** de 274,76 a 226,39 USD (−17,6%) con la tasa ya fija y el IPC en +2,4%. Ni el tabulado ni la metodología lo explican.

- **Quiebre de serie:** según la nota del cuadro 1, la CFBC 2026 reemplaza a la Canasta Familiar Básica (CFB) de 1982 y la serie **no es comparable desde julio de 2026**. El modelo tiene que llevar la versión de la canasta (`CFB 1982` o `CFBC 2026`).
- **Valores con hasta 17 decimales** (por ejemplo `845.94539713020265`). Usan **punto** decimal, a diferencia de las otras fuentes del INEC.
- La clasificación de grupos y subgrupos es **propia de la canasta**, según la nota del cuadro. No es la CCIF del IPC.
- Las ciudades se resuelven a cantón (Guayaquil → `0901`) con `ref.alias_geografia`. Región y Nacional son dominios que no corresponden a un código DPA.
