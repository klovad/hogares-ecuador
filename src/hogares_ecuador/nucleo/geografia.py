"""Resolución de códigos DPA contra ref y registro en hogares.dim_ubicacion_reportada.

Las fuentes de hogares publican códigos (no solo nombres), a veces sin ceros a la izquierda
(MIES, ENEMDU anual). Se restituye el largo y se busca en ref.dim_parroquia /
ref.dim_canton. Un código histórico con correspondencia oficial en ref.correspondencia_dpa
se resuelve a la parroquia vigente (RESUELTA_POR_CORRESPONDENCIA). Un código que la DPA 2026
no contiene y sin correspondencia no es un error de la fuente: queda en la dimensión con
estado CODIGO_SIN_EQUIVALENTE_DPA (G12) y conserva el cantón que publica la fuente, para que
las vistas por cantón no lo pierdan.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

import psycopg

from hogares_ecuador.nucleo.carga import upsert_via_temp

LARGO = {"PARROQUIA": 6, "CANTON": 4}


def normalizar_codigo(codigo: str, nivel: str) -> str:
    """'10851' → '010851'. Un código no numérico se devuelve tal cual (sin espacios)."""
    c = str(codigo).strip()
    return c.zfill(LARGO[nivel]) if c.isdigit() else c


@dataclass(frozen=True)
class Ubicacion:
    nivel: str
    codigo: str
    nombre: str = ""
    codigo_canton_fuente: str = ""  # cantón publicado por la fuente, si lo trae


class ResolutorDPA:
    def __init__(self, conn: psycopg.Connection):
        self.parroquias = {
            cod: (pid, cid)
            for cod, pid, cid in conn.execute(
                "SELECT codigo_inec, parroquia_id, canton_id FROM ref.dim_parroquia"
            )
        }
        self.cantones = dict(
            conn.execute("SELECT codigo_inec, canton_id FROM ref.dim_canton").fetchall()
        )
        # código histórico → código vigente (ref.correspondencia_dpa, decisión E13)
        self.correspondencias = dict(
            conn.execute(
                "SELECT codigo_historico, codigo_vigente FROM ref.correspondencia_dpa"
            ).fetchall()
        )

    def resolver(self, u: Ubicacion) -> tuple[int | None, int | None, str]:
        """(canton_id, parroquia_id, estado)."""
        cod = normalizar_codigo(u.codigo, u.nivel)
        if u.nivel == "PARROQUIA" and cod in self.parroquias:
            pid, cid = self.parroquias[cod]
            return cid, pid, "RESUELTA"
        vigente = self.correspondencias.get(cod) if u.nivel == "PARROQUIA" else None
        if vigente in self.parroquias:
            pid, cid = self.parroquias[vigente]
            return cid, pid, "RESUELTA_POR_CORRESPONDENCIA"
        if u.nivel == "CANTON" and cod in self.cantones:
            return self.cantones[cod], None, "RESUELTA"
        canton = (
            normalizar_codigo(u.codigo_canton_fuente, "CANTON")
            if u.codigo_canton_fuente
            else ""
        )
        return self.cantones.get(canton), None, "CODIGO_SIN_EQUIVALENTE_DPA"


def registrar_ubicaciones(
    conn: psycopg.Connection, fuente: str, ubicaciones: Iterable[Ubicacion]
) -> tuple[int, int]:
    """Inserta o actualiza las ubicaciones de una fuente. Devuelve (total, sin equivalente en la DPA ni correspondencia)."""
    res = ResolutorDPA(conn)
    filas, sin_resolver = [], 0
    for u in set(ubicaciones):
        cid, pid, estado = res.resolver(u)
        sin_resolver += estado == "CODIGO_SIN_EQUIVALENTE_DPA"
        filas.append((fuente, u.nivel, normalizar_codigo(u.codigo, u.nivel), u.nombre,
                      cid, pid, estado))  # fmt: skip
    upsert_via_temp(
        conn,
        "hogares",
        "dim_ubicacion_reportada",
        [
            "fuente",
            "nivel",
            "codigo_reportado",
            "nombre_reportado",
            "canton_id",
            "parroquia_id",
            "estado_resolucion",
        ],  # fmt: skip
        ["fuente", "nivel", "codigo_reportado", "nombre_reportado"],
        ["canton_id", "parroquia_id", "estado_resolucion"],
        filas,
        actualiza_fecha=False,
    )
    return len(filas), sin_resolver
