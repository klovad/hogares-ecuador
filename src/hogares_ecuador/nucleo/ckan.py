"""Cliente mínimo de la API CKAN de datosabiertos.gob.ec (solo lectura)."""

from __future__ import annotations

import json
import urllib.parse

from hogares_ecuador.nucleo import descarga

API = "https://www.datosabiertos.gob.ec/api/3/action/"


def accion(nombre: str, **params) -> dict:
    url = API + nombre + "?" + urllib.parse.urlencode(params)
    datos = json.loads(descarga.leer_texto(url))
    if not datos.get("success"):
        raise RuntimeError(f"CKAN {nombre} falló: {datos.get('error')}")
    return datos["result"]


def paquetes(q: str, organizacion: str | None = None, filas: int = 100) -> list[dict]:
    params = {"q": q, "rows": filas, "sort": "metadata_modified desc"}
    if organizacion:
        params["fq"] = f"organization:{organizacion}"
    return accion("package_search", **params)["results"]


def paquete(id_: str) -> dict:
    return accion("package_show", id=id_)
