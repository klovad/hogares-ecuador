# hogares-ecuador

Dominio **personas y hogares** del ecosistema de datos económicos públicos del Ecuador:
población, empleo, pobreza, remesas, transferencias sociales y costo de vida.

Comparte la base Postgres del ecosistema (`benchmark_cartera_depositos`) con
benchmark-bancos y empresas-ecuador. Lo global (contrato de integración, decisiones
G1–G12, arquitectura) está en [`../economia-ecuador-docs/`](../economia-ecuador-docs/).

| Esquema | Capa | Quién lo ve |
|---|---|---|
| `meta_hogares` | control: migraciones, archivos, corridas, calidad | ETL |
| `staging_hogares` | datos tipados por fuente + cuarentena (`rechazo`) | ETL |
| `hogares` | esquema estrella (consumo) | `marts_lectura` |
| `ref` | dimensiones comunes (fecha, DPA, CIIU); dueño: empresas-ecuador | `marts_lectura` |

## Uso

```powershell
uv sync
uv run hogares-ecuador migrate          # aplica sql/ pendientes
uv run hogares-ecuador fuentes          # lista las fuentes registradas
uv run hogares-ecuador actualizar       # descarga lo nuevo y carga
```

El `.env` apunta a la base compartida y al rol del ETL (ver `.env.example`).

## Documentación

| Tema | Documento |
|---|---|
| Fuentes, prioridad y estado | [`docs/fuentes_datos.md`](docs/fuentes_datos.md) |
| Perfil real de cada fuente | [`docs/fuentes/`](docs/fuentes/) |
| Decisiones propias del repo | [`docs/decisiones.md`](docs/decisiones.md) |
| Hoja de ruta | [`docs/roadmap.md`](docs/roadmap.md) |

Antes de commitear:

```powershell
uv run ruff check . ; uv run ruff format --check . ; uv run pytest -m "not integration"
```
