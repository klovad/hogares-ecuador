# BCE: remesas de trabajadores

- **URL:** `https://contenido.bce.fin.ec/documentos/Estadisticas/SectorExterno/BalanzaPagos/Remesas/`
  - `BDD_Remesas_de_trabajadores.csv` (35,9 MB)
  - `BDD_Remesas_de_trabajadores_entidad.csv` (32 KB)
- **Perfil:** 2026-11-30, `Last-Modified` 30-sep-2026; archivos en `data/raw/remesas/2026-09-30/`.
- **Formato:** UTF-8 con BOM, separador `|`, coma decimal, sin comillas. Descarga directa (sin JavaScript).

## Archivo por ubicación (234.453 filas, 19 columnas)

| Columna | Valores |
|---|---|
| `anio`, `mes`, `trimestre` | 2025-01 a **2026-06** (18 meses). El grano es **mensual**, aunque se publica cada trimestre |
| `descr_tipo_operacion` | un solo valor: REMESAS DE TRABAJADORES |
| `descr_tipo_transaccion` | RECIBIDAS, ENVIADAS |
| `descr_tipo_entidad` | REMESADORAS; BANCOS; COOPERATIVAS DE AHORRO - CRÉDITO Y MUTUALISTAS |
| `descr_continente`, `cod_pais`, `descr_pais` | 211 países con código ISO 3166-1 numérico (`840` = Estados Unidos). Se enlazan a `ref.dim_pais` por código y, si no aparece, por `ref.alias_codigo_pais`: `736` SUDÁN (código anterior a 2011, hoy `729`). `689` KOSOVO no tiene código ISO y queda `PAIS_SIN_CODIGO_ISO` |
| `descr_region`, `cod_provincia`, `cod_canton`, `cod_parroquia` y sus nombres | códigos DPA con ceros a la izquierda; 24 provincias, 222 cantones, 1.075 parroquias |
| `descr_sector` | URBANO, RURAL |
| `monto_USD`, `numero_giros` | sin vacíos, sin negativos y sin texto |

- **Grano:** mes × transacción × tipo de entidad × país × parroquia × sector. No hay duplicados.
- **Totales:** en 2025 se recibieron 4.003,2 MUSD y se enviaron 220,7 MUSD. En el primer semestre de 2026 se recibieron 3.898,0 MUSD.
- **Geografía contra `ref`:**
  - el 99,92% de las filas resuelve directo;
  - **no resuelven** `170202` CAYAMBE (150 filas) y `140157` SEVILLA DON BOSCO (45 filas). En los dos casos el código de parroquia no lleva el prefijo de su cantón actual (1413). Juntos suman el 0,01% del monto;
  - todos los cantones resuelven.
- **Parroquias urbanas:** vienen separadas (por ejemplo `090112` TARQUI, en Guayaquil). En `ref` son tipo URBANA y apuntan a su cabecera mediante `cabecera_id`.
- **Pendientes:**
  - ⚠️ el archivo solo trae desde enero de 2025. Hay que buscar si el BCE publica la serie anterior en otro archivo;
  - ⚠️ no indica si el último trimestre es provisional.

## Archivo por entidad (8 columnas)

`anio`, `mes`, `trimestre`, `descr_tipo_transaccion`, `descr_tipo_entidad`, `descr_entidad`, `monto_USD` y `numero_giros`.

- La entidad viene **solo como nombre**, sin RUC (por ejemplo BANCO DELBANK o ECUAGIROS BANCO BOLIVARIANO).
- El cruce con `marts.dim_entidad` de bancos tendría que hacerse por nombre, con una tabla de equivalencias revisada a mano.
