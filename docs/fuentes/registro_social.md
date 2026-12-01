# Unidad del Registro Social: hogares

- **CKAN:** `urs_hogares_2026` (organización `unidad-del-registro-social`, modificado el 16-jul-2026).
  - Recursos: `hogares_rs18.csv` (288,5 MB), diccionario `urs_hogares_dd_2026enero.xlsx` y metadatos (PM).
  - También existen `urs_personas_2026` (`personas_rs18.csv`, 335 MB) y `urs_nucleos_2026` (`nucleos_rs18.csv`, 137 MB), todavía sin perfilar.
- **Corte:** 06-ene-2026, según el diccionario.
- **Perfil:** 2026-11-30, archivo en `data/raw/registro_social/2026-01/`.
- **Formato:** ASCII, separador `,`, sin BOM, sin vacíos.

## Qué es cada fila

El diccionario dice que es una base **"agregada a nivel de parroquia"**. Cada fila es una combinación de:

- parroquia y área;
- 23 variables categóricas de vivienda (`s3_vi*`) y de hogar (`s4_ho*`);
- `decil` (1 a 10);
- `tipo_pob_irs25`: No pobre, Pobre moderado, Pobre extremo, según el Índice del Registro Social 2025 (modelo XGBoost).

Las medidas son `tot_hogares`, `tot_nucleos` y `tot_personas`.

- 2.802.641 filas **sin duplicados en las dimensiones**: es un cubo.
- El 92,3% de las celdas tiene `tot_hogares = 1`.
- **Totales:** 3.451.691 hogares y 11.501.002 personas registradas.
- El catálogo de categorías está en la hoja `Catalogo 2026` del diccionario (por ejemplo `s3_vi01`: 1 Casa/Villa … 7 Otro).

## Geografía

- `s1_id04/05/06_cod`: códigos DPA de 2, 4 y 6 dígitos, con ceros a la izquierda.
- El 99,79% resuelve contra `ref`. **No resuelve `140157`** (5.819 celdas).
- Igual que en MIES, las parroquias urbanas vienen agregadas en la cabecera: 1.042 parroquias distintas.
- `s4_ho22` usa `-1` en 146.468 filas. El catálogo debe aclarar su significado; no se convierte en NULL.
