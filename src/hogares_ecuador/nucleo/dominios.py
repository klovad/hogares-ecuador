"""Dominios de publicación del INEC (Nacional, regiones y ciudades) que comparten la canasta
y el IPC. Cada nombre literal de la fuente se normaliza a un código estable; las ciudades
se asocian a su cantón en ref por nombre (no por código escrito a mano).
"""

from __future__ import annotations

import psycopg

from hogares_ecuador.nucleo.carga import upsert_via_temp
from hogares_ecuador.nucleo.texto import normalizar_nombre

# código → (nombre, tipo, nombre del cantón en ref.dim_canton)
DOMINIOS = {
    "NACIONAL": ("Nacional", "NACIONAL", None),
    "URBANO": ("Urbano", "AREA", None),
    "RURAL": ("Rural", "AREA", None),
    "COSTA": ("Región Costa", "REGION", None),
    "SIERRA": ("Región Sierra", "REGION", None),
    "GUAYAQUIL": ("Guayaquil", "CIUDAD", "GUAYAQUIL"),
    "ESMERALDAS": ("Esmeraldas", "CIUDAD", "ESMERALDAS"),
    "MACHALA": ("Machala", "CIUDAD", "MACHALA"),
    "MANTA": ("Manta", "CIUDAD", "MANTA"),
    "SANTO_DOMINGO": ("Santo Domingo", "CIUDAD", "SANTO DOMINGO"),
    "QUITO": ("Quito", "CIUDAD", "DISTRITO METROPOLITANO DE QUITO"),
    "LOJA": ("Loja", "CIUDAD", "LOJA"),
    "CUENCA": ("Cuenca", "CIUDAD", "CUENCA"),
    "AMBATO": ("Ambato", "CIUDAD", "AMBATO"),
}
# nombre literal normalizado → código
ALIAS = {
    "NACIONAL": "NACIONAL", "REGION COSTA": "COSTA", "RCOSTA": "COSTA", "COSTA": "COSTA",
    "REGION SIERRA": "SIERRA", "RSIERRA": "SIERRA", "SIERRA": "SIERRA",
    "SANTO DOMINGO": "SANTO_DOMINGO", "SANTO DOMINGO DE LOS COLORADOS": "SANTO_DOMINGO",
    "STO DOMINGO": "SANTO_DOMINGO",
}  # fmt: skip


def codigo(nombre_literal: str) -> str:
    n = normalizar_nombre(nombre_literal)
    if n in ALIAS:
        return ALIAS[n]
    if n.replace(" ", "_") in DOMINIOS:
        return n.replace(" ", "_")
    raise ValueError(f"Dominio no reconocido: {nombre_literal!r}")


def registrar(conn: psycopg.Connection, fuente: str, codigos: set[str]) -> None:
    cantones = {
        normalizar_nombre(n): (cid, cod)
        for cid, n, cod in conn.execute(
            "SELECT canton_id, canton, codigo_inec FROM ref.dim_canton WHERE vigente"
        )
    }
    filas = []
    for c in sorted(codigos):
        nombre, tipo, canton = DOMINIOS[c]
        cid = None
        if canton:
            if normalizar_nombre(canton) not in cantones:
                raise ValueError(
                    f"Cantón {canton!r} de la ciudad {nombre} no está en ref.dim_canton"
                )
            cid = cantones[normalizar_nombre(canton)][0]
        filas.append((fuente, c, nombre, tipo, cid))
    upsert_via_temp(conn, "hogares", "dim_dominio_estadistico",
                    ["fuente", "codigo", "nombre", "tipo", "canton_id"], ["fuente", "codigo"],
                    ["nombre", "tipo", "canton_id"], filas, actualiza_fecha=False)  # fmt: skip
