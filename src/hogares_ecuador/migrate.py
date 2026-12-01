"""Etapa `migrate`: aplica las `sql/NN_*.sql` pendientes y registra cada una con su sha256.

Versión simplificada de benchmark-bancos (allí hay sondas y baseline porque existían bases
anteriores al registro; aquí el registro existe desde la primera migración).

- La base y el rol son los de benchmark-bancos (una sola base para el ecosistema); este
  repo solo crea sus esquemas. `sql/admin/` no se aplica desde aquí.
- El registro vive en `meta_hogares.schema_migrations`, separado del `meta` de bancos:
  cada repo lleva el suyo.
- Cada migración corre en su propia transacción, junto con su registro: o queda aplicada
  y anotada, o no queda nada.
- Si un archivo ya aplicado cambió (sha256 distinto) se avisa y NO se vuelve a correr:
  las migraciones aplicadas no se editan, se agrega una nueva.
"""

import hashlib
import logging
from pathlib import Path

import psycopg

from hogares_ecuador.config.settings import DB_CONFIG, SQL_DIR

log = logging.getLogger(__name__)

_EXCLUIDAS: set[str] = set()

# Mismo DDL que sql/01_schema_meta.sql (meta_hogares.schema_migrations).
_DDL_REGISTRO = """
CREATE SCHEMA IF NOT EXISTS meta_hogares;
CREATE TABLE IF NOT EXISTS meta_hogares.schema_migrations (
    archivo     TEXT PRIMARY KEY,
    sha256      TEXT NOT NULL,
    aplicada_en TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""


def archivos_migracion(sql_dir: Path = SQL_DIR) -> list[Path]:
    return sorted(
        p for p in sql_dir.glob("[0-9][0-9]_*.sql") if p.name not in _EXCLUIDAS
    )


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pendientes(conn: psycopg.Connection, sql_dir: Path = SQL_DIR) -> list[Path]:
    registradas = dict(
        conn.execute(
            "SELECT archivo, sha256 FROM meta_hogares.schema_migrations"
        ).fetchall()
    )
    faltan = []
    for path in archivos_migracion(sql_dir):
        previo = registradas.get(path.name)
        if previo is None:
            faltan.append(path)
        elif previo != sha256(path):
            log.warning(
                "%s cambió después de aplicada; no se vuelve a correr. "
                "Agrega una migración nueva en lugar de editarla.",
                path.name,
            )
    return faltan


def migrate(solo_estado: bool = False) -> int:
    with psycopg.connect(**DB_CONFIG) as conn:
        conn.execute(_DDL_REGISTRO)
        conn.commit()
        faltan = pendientes(conn)
        if not faltan:
            log.info("Base al día: 0 migraciones pendientes.")
            return 0
        for path in faltan:
            if solo_estado:
                log.info("Pendiente: %s", path.name)
                continue
            log.info("Aplicando %s", path.name)
            with conn.transaction():
                conn.execute(path.read_text(encoding="utf-8"))
                conn.execute(
                    "INSERT INTO meta_hogares.schema_migrations (archivo, sha256) VALUES (%s, %s)",
                    (path.name, sha256(path)),
                )
        log.info(
            "%d migraciones %s.",
            len(faltan),
            "pendientes" if solo_estado else "aplicadas",
        )
    return 0
