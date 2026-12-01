"""Carga a staging: COPY a una tabla temporal + INSERT ... ON CONFLICT con CDC por columnas.

Portado de benchmark-bancos (load_postgres.py::_upsert_bce_via_temp). Es lo único
específico de Postgres en la carga (`COPY ... FROM STDIN`, `ON CONFLICT`): al portar a otro
motor se reemplaza por su bulk load + MERGE (ver "Portabilidad de motor" en
benchmark-bancos/docs/architecture.md).

- COPY no admite ON CONFLICT, por eso pasa por una tabla temporal que se descarta al
  terminar la transacción.
- El UPDATE solo ocurre si cambió alguna columna de `cols_cdc`: una fila igual no se
  reescribe ni mueve `fecha_actualizacion`. Correr la carga dos veces converge.
- `actualiza_fecha=False` para tablas sin `fecha_actualizacion` (dimensiones de consumo).
- Si `cols_cdc` está vacío (la llave es toda la fila), las filas existentes no se tocan.
"""

import logging
from collections.abc import Iterable, Sequence

import pandas as pd
import psycopg
from psycopg import sql

log = logging.getLogger(__name__)


def _limpio(valor):
    """NaN / NaT / pd.NA de pandas → NULL."""
    return None if valor is None or pd.isna(valor) else valor


def upsert_via_temp(
    conn: psycopg.Connection,
    esquema: str,
    tabla: str,
    columnas: Sequence[str],
    llave: Sequence[str],
    cols_cdc: Sequence[str],
    filas: Iterable[Sequence],
    actualiza_fecha: bool = True,
) -> tuple[int, int]:
    """Devuelve (filas enviadas, filas insertadas o actualizadas)."""
    destino = sql.Identifier(esquema, tabla)
    tmp = sql.Identifier(f"_tmp_{tabla}")
    cols = sql.SQL(", ").join(map(sql.Identifier, columnas))
    with conn.cursor() as cur:
        cur.execute(
            sql.SQL(
                "CREATE TEMP TABLE {tmp} (LIKE {destino} INCLUDING DEFAULTS) ON COMMIT DROP"
            ).format(tmp=tmp, destino=destino)
        )
        enviadas = 0
        with cur.copy(
            sql.SQL("COPY {tmp} ({cols}) FROM STDIN").format(tmp=tmp, cols=cols)
        ) as cp:
            for fila in filas:
                cp.write_row([_limpio(v) for v in fila])
                enviadas += 1
        actualizar = [c for c in columnas if c not in llave]
        if not actualizar or not cols_cdc:
            cur.execute(
                sql.SQL(
                    """INSERT INTO {destino} ({cols}) SELECT {cols} FROM {tmp}
                       ON CONFLICT ({llave}) DO NOTHING"""
                ).format(
                    destino=destino,
                    cols=cols,
                    tmp=tmp,
                    llave=sql.SQL(", ").join(map(sql.Identifier, llave)),
                )  # fmt: skip
            )
            afectadas = cur.rowcount
            cur.execute(sql.SQL("DROP TABLE {tmp}").format(tmp=tmp))
            log.info(
                "%s.%s: %d filas enviadas, %d nuevas",
                esquema,
                tabla,
                enviadas,
                afectadas,
            )
            return enviadas, afectadas
        cur.execute(
            sql.SQL(
                """INSERT INTO {destino} ({cols}) SELECT {cols} FROM {tmp}
                   ON CONFLICT ({llave}) DO UPDATE SET {set}{fecha}
                   WHERE ({actual}) IS DISTINCT FROM ({nuevo})"""
            ).format(
                destino=destino,
                cols=cols,
                tmp=tmp,
                fecha=sql.SQL(
                    ", fecha_actualizacion = now()" if actualiza_fecha else ""
                ),
                llave=sql.SQL(", ").join(map(sql.Identifier, llave)),
                set=sql.SQL(", ").join(
                    sql.SQL("{c} = EXCLUDED.{c}").format(c=sql.Identifier(c))
                    for c in actualizar
                ),
                actual=sql.SQL(", ").join(
                    sql.Identifier(esquema, tabla, c) for c in cols_cdc
                ),
                nuevo=sql.SQL(", ").join(
                    sql.SQL("EXCLUDED.{c}").format(c=sql.Identifier(c))
                    for c in cols_cdc
                ),
            )
        )
        afectadas = cur.rowcount
        cur.execute(sql.SQL("DROP TABLE {tmp}").format(tmp=tmp))
    log.info(
        "%s.%s: %d filas enviadas, %d nuevas o cambiadas",
        esquema,
        tabla,
        enviadas,
        afectadas,
    )
    return enviadas, afectadas
