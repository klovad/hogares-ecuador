"""Ejecutor de reglas de calidad (docs/calidad_datos.md).

Cada regla activa de meta_hogares.regla_calidad es una consulta que devuelve las filas
que FALLAN. `evaluar()` corre todas dentro de la transacción de la carga; el orquestador
decide: si alguna ERROR falla, revierte la carga (el esquema hogares queda como estaba).
Los resultados se guardan después, en su propia transacción, para que queden aunque la
carga se revierta.
"""

import json
import logging
from dataclasses import dataclass

import psycopg

log = logging.getLogger(__name__)

MUESTRA = 20


@dataclass
class Resultado:
    codigo: str
    severidad: str
    descripcion: str
    filas_fallidas: int
    muestra: list


def evaluar(conn: psycopg.Connection) -> list[Resultado]:
    reglas = conn.execute(
        "SELECT codigo, severidad, descripcion, consulta FROM meta_hogares.regla_calidad"
        " WHERE activa ORDER BY codigo"
    ).fetchall()
    resultados = []
    for codigo, severidad, descripcion, consulta in reglas:
        n = conn.execute(f"SELECT count(*) FROM ({consulta}) AS x").fetchone()[0]
        muestra = []
        if n:
            muestra = [
                r[0]
                for r in conn.execute(
                    f"SELECT to_jsonb(x) FROM ({consulta}) AS x LIMIT {MUESTRA}"
                )
            ]
        nivel = (
            logging.ERROR
            if n and severidad == "ERROR"
            else logging.WARNING
            if n
            else logging.INFO
        )
        log.log(
            nivel, "Calidad %s [%s]: %d filas — %s", codigo, severidad, n, descripcion
        )
        resultados.append(Resultado(codigo, severidad, descripcion, n, muestra))
    return resultados


def bloqueantes(resultados: list[Resultado]) -> list[Resultado]:
    return [r for r in resultados if r.severidad == "ERROR" and r.filas_fallidas]


def guardar(
    conn: psycopg.Connection, corrida_id: int, resultados: list[Resultado]
) -> None:
    with conn.cursor() as cur:
        cur.executemany(
            """INSERT INTO meta_hogares.calidad_resultado (corrida_id, codigo, filas_fallidas, muestra)
               VALUES (%s, %s, %s, %s)
               ON CONFLICT (corrida_id, codigo) DO UPDATE
               SET filas_fallidas = EXCLUDED.filas_fallidas, muestra = EXCLUDED.muestra,
                   evaluada_en = now()""",
            [
                (
                    corrida_id,
                    r.codigo,
                    r.filas_fallidas,
                    json.dumps(r.muestra, default=str) if r.muestra else None,
                )
                for r in resultados
            ],
        )
