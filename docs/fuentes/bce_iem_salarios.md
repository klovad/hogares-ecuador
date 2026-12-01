# BCE: Información Estadística Mensual (IEM), cuadro 4.2.2 de salarios

Perfil del 2026-11-30. Archivos en `data/raw/bce_iem/m<número de edición>/`.

## Fuente

- **Publicación estatal:** Banco Central del Ecuador, IEM, capítulo "Precios, Salarios y Mercado Laboral".
- **Cuadro 4.2.2:** "Salario Unificado y Componentes Salariales del Sector Privado". El propio cuadro declara como fuente al **Ministerio de Trabajo** y cita en sus notas al pie el **Registro Oficial** (o el Boletín Diario) donde se publicó el acuerdo de cada año.
- **No se usan notas de prensa.**
- **URL:** `https://contenido.bce.fin.ec/documentos/PublicacionesNotas/Catalogo/IEMensual/m{NNNN}/IEM-422-e.xlsx`
  - Desde unos años atrás es `.xlsx`; las ediciones antiguas usan `IEM-422.xls`.
  - `NNNN` es el número de edición y sube 1 por mes: 2096 = octubre de 2026, 2036 = octubre de 2021, 1976 = octubre de 2016, 1928 = octubre de 2012, 1916 = octubre de 2011, 1856 = octubre de 2006.
  - El índice de ediciones está en `contenido.bce.fin.ec/iem-publicaciones/` (HTML estático, sin JavaScript). Cada edición enlaza a `Indices/m{NNNN}{MM}{AAAA}.html`.
- **Cobertura de cada edición:** la última trae solo unos 5 años (la de octubre de 2026 empieza en enero de 2022). La serie completa se arma con ediciones anteriores.

## Formato

- Excel de reporte, una sola hoja. Título en las filas 2 y 3 y encabezado en la fila que empieza con `Período`.
- Columnas: año (solo en la primera fila de cada año), mes en texto (`Enero`…), **Remuneraciones Unificadas** (= SBU), Décimo tercera remuneración, Décimo cuarta remuneración, TOTAL, IPC y SALARIO REAL.
- La edición de 2006 (m1856) tiene además "Componentes salariales en proceso de unificación".
- Notas al pie:
  - el décimo cuarto se muestra con el calendario de Sierra y Amazonía (agosto); en Costa e Insular se paga en marzo;
  - el décimo tercero se paga hasta el 24 de diciembre;
  - **el salario real se calcula con la base del IPC vigente en esa edición** (2004, 2014 o jul 2025 – jun 2026 = 100). Por eso el salario real de ediciones distintas no se puede mezclar.

## Serie SBU obtenida (USD por mes)

Valor constante dentro de cada año en todas las ediciones. Donde dos ediciones se superponen, **coinciden exactamente**:

- 2007–2011: m1916 y m1928;
- 2014–2016: m1976 y m2036.

| Año | SBU | Respaldo citado por el BCE | Edición |
|---|---|---|---|
| 2002 | 104,88 | — | m1856 (*) |
| 2003 | 121,91 | — | m1856 (*) |
| 2004 | 135,63 | — | m1856 (*) |
| 2005 | 150 | — | m1856 (*) |
| 2006 | 160 | — | m1856 (*) |
| 2007 | 170 | — | m1916, m1928 |
| 2008 | 200 | — | m1916, m1928 |
| 2009 | 218 | RO 498, 2do. Suplemento, 31-dic-2008 | m1916 |
| 2010 | 240 | RO 105, 11-ene-2010 | m1916, m1928 |
| 2011 | 264 | RO 358, Suplemento, 08-ene-2011 | m1916, m1928 |
| 2012 | 292 | RO 618, Suplemento, 13-ene-2012 | m1928 |
| 2013 | 318 | RO 867, Suplemento, 10-ene-2013 | m1976 |
| 2014 | 340 | RO 167, Suplemento, 22-ene-2014 | m1976, m2036 |
| 2015 | 354 | RO 429, 2do. Suplemento, 02-feb-2015 | m1976, m2036 |
| 2016 | 366 | Boletín Diario Suplemento 658, 29-dic-2015 | m1976, m2036 |
| 2017 | 375 | — | m2036 |
| 2018 | 386 | Boletín Diario Suplemento 154, 05-ene-2018 | m2036 |
| 2019 | 394 | Boletín Diario Suplemento 398, 03-ene-2019 | m2036 |
| 2020 | 400 | Boletín Diario Suplemento 120, 14-ene-2020 | m2036 |
| 2021 | 400 | Boletín Diario Suplemento 345, 08-dic-2020 | m2036 |
| 2022 | 425 | Boletín Diario Suplemento 604, 23-dic-2021 | m2096 |
| 2023 | 450 | — | m2096 |
| 2024 | 460 | Boletín Diario Suplemento 466, 28-dic-2023 | m2096 |
| 2025 | 470 | Boletín Diario Suplemento 708, 20-dic-2024 | m2096 |
| 2026 | 482 | Boletín Diario Suplemento 187, 18-dic-2025 | m2096 |

(*) La edición de 2006 titula el cuadro "Salario Unificado y Componentes Salariales **en
proceso de unificación**" y trae aparte los componentes todavía no unificados. Para
2002–2006, "Remuneraciones Unificadas" no equivale al SBU de los años siguientes y se
marca con `en_proceso_unificacion = true`.

**Cómo se asignan las notas a los años:** las notas no dicen a qué año corresponden. El
año se asigna por orden y por fecha de publicación (un acuerdo de diciembre rige desde
enero del año siguiente). Los años marcados con "—" no tienen nota en las ediciones
descargadas; se buscará en otras ediciones. ⚠️ Revisar la asignación nota → año contra la
marca `(n)` que el cuadro pone junto al año, antes de cargar.

## Cuadro relacionado: 4.2.3

"Salario Básico Unificado y Componentes Salariales: Valores Nominal y Real en Promedio del
Sector". Trae, desde 2010:

- el **salario nominal promedio**: SBU más los décimos prorrateados en 12 meses (por ejemplo 2020 = 466,63);
- un índice de salario real con la base del IPC vigente.

Es un derivado del 4.2.2: se puede cargar como serie aparte, pero no reemplaza al SBU.
