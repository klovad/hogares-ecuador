"""Configuración que depende del entorno: rutas y base de datos.

Igual que en benchmark-bancos: la raíz del proyecto sale de `HOGARES_HOME` o del primer
directorio con `pyproject.toml` desde el cwd hacia arriba (no de `__file__`, que con el
paquete instalado apunta a site-packages).
"""

import os
from pathlib import Path

from dotenv import load_dotenv


def _find_project_root() -> Path:
    if env := os.getenv("HOGARES_HOME"):
        return Path(env).resolve()
    cwd = Path.cwd().resolve()
    for d in (cwd, *cwd.parents):
        if (d / "pyproject.toml").exists():
            return d
    return cwd


PROJECT_ROOT = _find_project_root()
load_dotenv(PROJECT_ROOT / ".env")

RAW_DIR = PROJECT_ROOT / os.getenv("RAW_DIR", "data/raw")
SQL_DIR = PROJECT_ROOT / "sql"

DB_CONFIG = {
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": int(os.getenv("POSTGRES_PORT", "5432")),
    "dbname": os.getenv("POSTGRES_DB", "benchmark_cartera_depositos"),
    "user": os.getenv("POSTGRES_USER", "bp_etl"),
    "password": os.getenv("POSTGRES_PASSWORD", "changeme"),
}

# Esquemas de este dominio en la base compartida del ecosistema (sql/01_schema_meta.sql).
# Capa + dominio: staging_<dominio> y meta_<dominio> son internos; <dominio> y ref son
# de consumo. Al portar a un motor con catálogos (Databricks, Snowflake) el mapeo es
# staging_hogares -> staging.hogares, hogares -> gold.hogares.
SCHEMA_META = "meta_hogares"
SCHEMA_STAGING = "staging_hogares"
SCHEMA_DOMINIO = "hogares"
SCHEMA_REF = "ref"
