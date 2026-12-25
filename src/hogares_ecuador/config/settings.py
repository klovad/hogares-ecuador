"""Dominio de este repositorio: conexión, carpetas y esquemas (nucleo_ecuador.dominio).

La raíz del proyecto sale de `HOGARES_HOME` o del primer directorio con `pyproject.toml` desde el
cwd hacia arriba. La conexión se lee del `.env`.
"""

from nucleo_ecuador import Dominio

DOMINIO = Dominio.desde_entorno(
    "hogares", repo="hogares-ecuador", variable_raiz="HOGARES_HOME"
)
RAW_DIR = DOMINIO.raw_dir
SQL_DIR = DOMINIO.sql_dir
DB_CONFIG = DOMINIO.db_config
