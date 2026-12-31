# Hogares del Ecuador: datos abiertos

Reúne en Postgres los datos públicos sobre las personas y los hogares del Ecuador: cuántos
somos, en qué trabajamos, cuánto cuesta vivir y qué apoyo se recibe.

Es parte del proyecto [Datos económicos del Ecuador](https://github.com/klovad/economia-ecuador-docs),
que explica cómo se conecta con los demás temas.

## Qué contiene

| Tema | Qué hay | Fuente |
|---|---|---|
| Población | Estimada y proyectada por cantón, edad y sexo, 2010–2035 | INEC |
| Censo 2022 | Conteos por cantón; pobreza por NBI, déficit habitacional, analfabetismo y emigrantes por país | INEC |
| Empleo y pobreza | Encuesta ENEMDU 2025 e indicadores | INEC |
| Precios | Índice de precios al consumidor; el general, desde 1969 | INEC |
| Costo de vida | Canasta básica y salario básico | INEC y BCE |
| Remesas | Por parroquia, país y entidad, desde julio de 2025 | BCE |
| Bonos y pensiones | Beneficiarios por parroquia | MIES |
| Registro Social | Hogares por parroquia y características | URS |

Los datos de la encuesta ENEMDU son los microdatos anónimos que publica el INEC.

La lista completa, con el origen de cada archivo, está en
[`docs/fuentes_datos.md`](docs/fuentes_datos.md).

## Cómo funciona

1. **Descarga** el archivo oficial y lo guarda sin cambios en `data/raw/`.
2. **Limpia** los datos y los pasa a tablas internas. Lo que no se puede interpretar se
   aparta con su motivo; no se adivina.
3. **Revisa** con reglas de calidad: que los totales cuadren, que no falten periodos. Un
   error grave impide publicar.
4. **Publica** las tablas y vistas para consultar.

## Cómo usarlo

**Antes de empezar** necesitas [uv](https://docs.astral.sh/uv/) y la base compartida ya
creada, con las dimensiones comunes (`ref`). Los pasos y el orden están en la
[guía general](https://github.com/klovad/economia-ecuador-docs#3-cómo-ponerlo-en-marcha).

```powershell
# 1. Instalar
uv sync

# 2. Configurar: copia el ejemplo y pon en .env la contraseña de tu base
copy .env.example .env

# 3. Crear las tablas
uv run hogares-ecuador migrate

# 4. Ver las fuentes disponibles
uv run hogares-ecuador fuentes

# 5. Descargar y cargar todo, o solo una fuente
uv run hogares-ecuador actualizar
uv run hogares-ecuador actualizar --fuentes inec_ipc
```

`actualizar` se puede repetir: solo carga lo nuevo.

**Primera consulta:**

```sql
SELECT * FROM hogares.vw_poblacion_canton_anio LIMIT 12;
```

## Esquemas en la base

| Esquema | Para qué sirve |
|---|---|
| `hogares` | **Datos para consultar** |
| `ref` | Dimensiones compartidas: fechas, territorio, actividades, países |
| `staging_hogares` | Interno: datos limpios antes de publicar |
| `meta_hogares` | Interno: registro de cargas y resultados de calidad |

## Documentación

| Si quieres… | Lee |
|---|---|
| entender las tablas y cómo se relacionan | [`docs/modelo_propuesto.md`](docs/modelo_propuesto.md) |
| conocer cada archivo y sus particularidades | [`docs/fuentes/`](docs/fuentes/) |
| saber por qué se hizo así | [`docs/decisiones.md`](docs/decisiones.md) |
| ver lo hecho y lo que falta | [`docs/roadmap.md`](docs/roadmap.md) |

## Probar cambios

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest -m "not integration"    # no necesita base ni internet
```
