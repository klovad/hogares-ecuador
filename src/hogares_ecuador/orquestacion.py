"""Etapa `actualizar`: descubre, descarga y carga cada fuente, con calidad bloqueante.

Por fuente, todo en UNA transacción: staging + refresco del esquema hogares + reglas de
calidad. Si una regla ERROR falla, se revierte (el esquema hogares queda como estaba) y la
corrida termina con código 2. Rechazos y resultados de calidad se guardan después, en su
propia transacción, para que queden aunque la carga se revierta.

Códigos de salida (como benchmark-bancos): 0 OK; 1 error que cortó la corrida; 2 terminó
con errores (calidad bloqueante, rechazos o una fuente que falló); 75 otra corrida en curso.
"""

import json
import logging

import psycopg

from hogares_ecuador.config.settings import DB_CONFIG
from hogares_ecuador.fuentes import FUENTES
from hogares_ecuador.fuentes.base import ResultadoCarga
from hogares_ecuador.nucleo import calidad, meta

log = logging.getLogger(__name__)

# Clave de pg_advisory_lock: distinta de la de benchmark-bancos, misma base.
_BLOQUEO = "hogares-ecuador:actualizar"


class CalidadBloqueante(Exception):
    pass


def _guardar_rechazos(
    conn: psycopg.Connection, corrida_id: int, fuente: str, res: ResultadoCarga
) -> None:
    with conn.cursor() as cur:
        cur.executemany(
            """INSERT INTO staging_hogares.rechazo
                   (corrida_id, fuente, tipo_reporte, source_file, fila_num, motivo, detalle, fila)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
            [
                (
                    corrida_id,
                    fuente,
                    r.tipo_reporte or "establecimiento",
                    r.source_file,
                    r.fila_num,
                    r.motivo,
                    r.detalle,
                    json.dumps(r.fila, ensure_ascii=False),
                )
                for r in res.rechazos
            ],  # fmt: skip
        )


def actualizar(
    nombres: list[str] | None = None, descargar: bool = True, reprocesar: bool = False
) -> int:
    nombres = nombres or list(FUENTES)
    with psycopg.connect(**DB_CONFIG) as conn:
        if not conn.execute(
            "SELECT pg_try_advisory_lock(hashtext(%s))", (_BLOQUEO,)
        ).fetchone()[0]:
            log.error("Otra corrida de hogares-ecuador está en curso; no se hace nada.")
            return 75
        conn.commit()
        corrida_id = meta.iniciar_corrida(conn, "actualizar", nombres)
        codigo = 0
        for nombre in nombres:
            fuente = FUENTES[nombre]()
            res, resultados = ResultadoCarga(), []
            try:
                archivos = fuente.descubrir(en_disco=not descargar)
                if descargar:
                    archivos = fuente.descargar(archivos)
                with conn.transaction():
                    res = fuente.cargar(conn, archivos, corrida_id, reprocesar)
                    resultados = calidad.evaluar(conn)
                    if malos := calidad.bloqueantes(resultados):
                        raise CalidadBloqueante(", ".join(r.codigo for r in malos))
                log.info("%s: %d filas, %d nuevas o cambiadas, %d rechazos", nombre,
                         res.filas, res.cambiadas, len(res.rechazos))  # fmt: skip
                for aviso in res.avisos:
                    log.info("%s: %s", nombre, aviso)
                if res.rechazos:
                    codigo = 2
            except CalidadBloqueante as e:
                log.error("%s: reglas ERROR fallaron (%s); carga revertida.", nombre, e)
                codigo = 2
            except Exception:
                log.exception("%s: falló la carga", nombre)
                codigo = 2
            with conn.transaction():
                calidad.guardar(conn, corrida_id, resultados)
                _guardar_rechazos(conn, corrida_id, nombre, res)
        estado = "OK" if codigo == 0 else "CON ERRORES"
        meta.cerrar_corrida(conn, corrida_id, estado, codigo)
        conn.execute("SELECT pg_advisory_unlock(hashtext(%s))", (_BLOQUEO,))
        conn.commit()
        log.info("Corrida %d terminó: %s (código %d)", corrida_id, estado, codigo)
        return codigo
