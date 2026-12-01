"""Descarga HTTP con reintentos, a un archivo .part que se renombra al terminar."""

from __future__ import annotations

import logging
import shutil
import urllib.request
from pathlib import Path

from hogares_ecuador.nucleo.red import con_reintentos

log = logging.getLogger(__name__)

UA = {"User-Agent": "Mozilla/5.0 (hogares-ecuador ETL)"}


def abrir(url: str, timeout: int = 120):
    return urllib.request.urlopen(
        urllib.request.Request(url, headers=UA), timeout=timeout
    )


def leer_texto(url: str, timeout: int = 120) -> str:
    def op():
        with abrir(url, timeout) as r:
            return r.read().decode("utf-8", errors="replace")

    return con_reintentos(op, f"GET {url}")


def existe(url: str) -> bool:
    import urllib.error

    req = urllib.request.Request(url, method="HEAD", headers=UA)
    try:
        with con_reintentos(
            lambda: urllib.request.urlopen(req, timeout=60), f"HEAD {url}"
        ):
            return True
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise


def bajar(url: str, destino: Path, timeout: int = 1800) -> Path:
    if destino.exists():
        return destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + ".part")

    def op():
        with abrir(url, timeout) as r, open(parcial, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)

    con_reintentos(op, f"descarga {url}")
    parcial.replace(destino)
    log.info("Descargado %s (%d bytes)", destino.name, destino.stat().st_size)
    return destino
