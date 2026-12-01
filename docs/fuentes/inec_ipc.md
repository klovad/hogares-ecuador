# INEC: Índice de Precios al Consumidor (IPC)

Perfil del 2026-11-30. Archivos en `data/raw/ipc/`.

## Cambio de base (clave para el modelo)

- **Desde julio de 2026 el IPC tiene base julio 2025 – junio 2026 = 100**, con una canasta nueva y la CCIF 2018. Reemplaza al IPC base 2014 = 100, que usaba la CCIF 1999.
- El INEC empalmó la serie anterior con **coeficientes de empalme** por CCIF y ciudad. Los tabulados vigentes ya traen la historia empalmada a la base nueva.
- Fuentes metodológicas: `Metodologia_Indice_de_Precios_al_Consumidor_IPC.pdf`, la ficha y la presentación metodológica, y la "Nota Técnica empalme de series IPC" (`Inflacion/2026/julio/`).

## Dónde están los archivos

Las páginas `/indice-de-precios-al-consumidor-{AAAA}/` sí traen enlaces directos y no necesitan JavaScript. La página genérica `/indice-de-precios-al-consumidor/` no los trae.

Cada mes se publica en `documentos/web-inec/Inflacion/{AAAA}/{mes}/`, con el mes en minúscula desde 2026; en 2025 iba con mayúscula y a veces con espacios (`Tabulados%20y%20series...`). Los archivos se descubren desde la página del año, no armando la URL.

| Archivo | Contenido | Nivel más fino |
|---|---|---|
| `Estructura_canasta_IPC_base_jul25-jun26.xlsx` (una vez por base) | **Ponderaciones** por CCIF × dominio. 13 divisiones, 43 grupos, 90 clases, 156 subclases y **348 productos**. 12 dominios: Nacional, 9 ciudades, Región Costa, Región Sierra | producto × ciudad |
| `Clasificacion_productos_IPC_base_jul25-jun26.xlsx` (una vez por base) | Los 348 productos con su ponderación nacional y 4 marcas de la fuente: Alimento/No alimento, Con IVA/Sin IVA, Bien/Servicio, Combustible/No combustible | producto |
| `Tabulados_y_series_historicas_CSV.zip` (mensual) | `DECON_01`: índice general nacional **desde enero de 1969**, con variaciones mensual, anual y acumulada. `DECON_02`: índice por **CCIF hasta producto**, uno por dominio (12), con ponderación; **solo desde julio de 2026**. `DECON_03`: incidencias mensuales por división. `DECON_04`: índices por indicador descriptivo desde 2006 | producto × ciudad × mes |
| `IPC_comprueba_calculo_usuario_{AAAA}_{MM}.xls` (mensual) | Hoja "Índice": nombre, nivel, CCIF, ponderador nacional, índice del mes e índice ponderado. Sirve para conciliar | producto, nacional |
| `Series_empalmadas.zip` (una vez) | Índice empalmado por CCIF × dominio, **enero de 2005 – junio de 2026**. Llega **solo hasta clase** (90 clases): no tiene subclase ni producto | clase × ciudad × mes |
| `Factores_de_empalme_IPC.zip` (una vez) | Coeficientes de empalme por CCIF y ciudad (125 filas), con la correspondencia **CCIF 1999 ↔ CCIF 2018** (40 códigos cambian), y coeficientes por indicador descriptivo (por ejemplo combustibles 0,538) | clase × ciudad |

**Microdato de precios** (cotización por establecimiento): no es público. El catálogo ANDA del INEC no tiene ninguna entrada del IPC. El nivel más fino publicado es el **índice por producto y ciudad**, junto con su ponderación.

## Formato de los CSV

- Son CSV de reporte: UTF-8 con BOM, separador `,`, todo entre comillas, títulos en las primeras 6 filas y notas al pie. El encabezado empieza en la fila que comienza con `"Nivel"` o `"Periodo"`.
- **Formato ancho:** una columna por mes (`jul-26`, `ago-26`…) en DECON_02 y en la serie empalmada; una por mes del año (Enero…Diciembre) en DECON_01.
- Números con punto decimal y a veces en notación científica (`1.29E-2`).
- `Nivel` es literal (General, División, Grupo, Clase, Subclase, Producto). El código CCIF es texto de 2 a 7 dígitos.
- Vacíos donde no hay dato: en DECON_04, Con IVA y Sin IVA empiezan después de 2006.

## Validaciones de control

- La suma de la ponderación nacional de los 348 productos es 1,0000.
- Octubre de 2026: índice general 101,4778 y variación mensual 0,333%. La suma de incidencias es igual a la variación del total, según la nota de la fuente.
- Las ponderaciones de los dominios son la participación de cada ciudad en el gasto nacional (Guayaquil 0,337 y Quito 0,317 del total); las de cada ciudad suman la de su región.

## Trampas

1. **Dos bases y dos clasificaciones.** Los índices por producto existen solo desde julio de 2026. Antes solo hay series empalmadas hasta clase. Un análisis por producto anterior a julio de 2026 necesitaría la serie base 2014 original, con su CCIF 1999 y sin empalmar.
2. Los tabulados mensuales **reescriben la historia** cada mes, porque DECON_01 y DECON_04 traen la serie completa. Se carga con CDC: si cambia un valor histórico, queda registrado como revisión.
3. Cada mes se publica una nueva versión del zip con el mismo nombre en otra carpeta. La llave de idempotencia es la ruta más el sha256, como en el resto del ecosistema.
