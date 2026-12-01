"""Control de ingesta en meta_hogares: archivos cargados (sha256) y corridas.

Mismo patrón que benchmark-bancos (load_postgres.py::is_source_loaded y
register_source_file), con `fecha_corte` y la corrida que cargó cada archivo.
"""

import hashlib
from datetime import date
from pathlib import Path

import psycopg

from hogares_ecuador.config.settings import RAW_DIR


def sha256_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def ruta_relativa(ruta: Path) -> str:
    """Clave de meta_hogares.source_files: ruta relativa a data/raw/, con '/'."""
    return ruta.resolve().relative_to(RAW_DIR.resolve()).as_posix()


def ya_cargado(conn: psycopg.Connection, source_file: str, source_hash: str) -> bool:
    return (
        conn.execute(
            "SELECT 1 FROM meta_hogares.source_files"
            " WHERE source_file = %s AND source_hash = %s",
            (source_file, source_hash),
        ).fetchone()
        is not None
    )


def registrar_archivo(
    conn: psycopg.Connection,
    source_file: str,
    source_hash: str,
    fuente: str,
    tipo_reporte: str,
    fecha_corte: date,
    filas: int,
    corrida_id: int | None,
) -> None:
    conn.execute(
        """INSERT INTO meta_hogares.source_files
               (source_file, source_hash, fuente, tipo_reporte, fecha_corte, filas, corrida_id)
           VALUES (%s, %s, %s, %s, %s, %s, %s)
           ON CONFLICT (source_file) DO UPDATE SET source_hash = EXCLUDED.source_hash,
               fecha_corte = EXCLUDED.fecha_corte, filas = EXCLUDED.filas,
               corrida_id = EXCLUDED.corrida_id, loaded_at = now()""",
        (
            source_file,
            source_hash,
            fuente,
            tipo_reporte,
            fecha_corte,
            filas,
            corrida_id,
        ),
    )


def iniciar_corrida(conn: psycopg.Connection, etapa: str, fuentes: list[str]) -> int:
    corrida_id = conn.execute(
        "INSERT INTO meta_hogares.corrida (etapa, fuentes) VALUES (%s, %s)"
        " RETURNING corrida_id",
        (etapa, fuentes),
    ).fetchone()[0]
    conn.commit()
    return corrida_id


def cerrar_corrida(
    conn: psycopg.Connection, corrida_id: int, estado: str, codigo_salida: int
) -> None:
    conn.execute(
        "UPDATE meta_hogares.corrida SET fin = now(), estado = %s, codigo_salida = %s"
        " WHERE corrida_id = %s",
        (estado, codigo_salida, corrida_id),
    )
    conn.commit()
