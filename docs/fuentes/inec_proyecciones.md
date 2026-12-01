# INEC: estimaciones y proyecciones de población (Censo 2022, revisión 2024)

- **URL:** `ecuadorencifras.gob.ec/documentos/web-inec/Poblacion_y_Demografia/Proyecciones_Poblacionales/censo_2022/revision_2024_areas/Tabulados_Estimacion_Proyeccion_v2.xlsx`
  - Enlazado desde `/proyecciones-poblacionales/`.
  - 55,9 MB. La ruta dice "revisión 2024"; `dominios/hogares.md` decía "rev. 2025".
- **Perfil:** 2026-11-30, archivo en `data/raw/proyecciones/rev2024/`.
- **Formato:** Excel de reporte con 40 hojas, en tres niveles (1.x nacional, 2.x provincial, 3.x cantonal):

| Hojas | Contenido |
|---|---|
| x.1, x.2, x.3 | edad simple, grupos quinquenales y etapas de vida, por sexo |
| x.4, x.5, x.6 | lo mismo, además por área |
| x.7, x.8 | indicadores demográficos |
| x.9 a x.12 | gráficos |

## Hoja que se carga: 3.4 (cantón × edad simple × área × sexo, 2010–2035)

- 22.561 filas × 162 columnas. Los encabezados ocupan 4 filas (13 a 16):
  - tipo: **Estimaciones** 2010–2022 y **Proyecciones** 2023–2035;
  - año;
  - área: Urbano, Rural;
  - sexo: Hombre, Mujer, Total.
- Columnas de llave: `Código Provincia` (`01`), `Provincia`, `Código Cantón` (`0101`, con ceros) y `Edad` (0, 1, … y una fila `Total` por cantón).
- **Hay que descartar** las filas `Total` por cantón, la fila `Total Nacional` y las notas.

## Notas de la fuente

- "Los valores se encuentran al 30 de junio de cada año": la población es a mitad de año. Se usa `fecha_id` = 31-dic del año, según la convención del contrato, y la referencia al 30 de junio se documenta en el `COMMENT`.
- La población por área es "una estimación derivada de las proyecciones cantonales".
- Se ajustó por redondeo en los niveles provincial y cantonal: la suma de los cantones puede no igualar exactamente al total nacional. La conciliación es WARN, con tolerancia.
