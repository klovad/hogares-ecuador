"""Lectura de CSV "de reporte" del INEC: títulos arriba, una fila de encabezado y notas al pie.

El bloque de datos empieza en la primera línea cuyo primer campo es uno de `inicios`
(p. ej. "Nivel" o "Periodo") y termina en la primera línea vacía o de notas.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

import pandas as pd

FIN = ("Nota", "Fuente", "(-)", "Elaboración", "Los índices")


def leer_bloque(ruta: Path, inicios: tuple[str, ...]) -> pd.DataFrame:
    return leer_bloque_texto(ruta.read_text(encoding="utf-8-sig"), inicios, ruta.name)


def leer_bloque_texto(
    texto: str, inicios: tuple[str, ...], nombre: str = ""
) -> pd.DataFrame:
    texto = texto.lstrip("﻿")
    if "�" in texto:
        raise ValueError(f"{nombre}: caracteres U+FFFD (codificación dañada)")
    filas = list(csv.reader(io.StringIO(texto)))
    i = next((k for k, f in enumerate(filas) if f and f[0].strip() in inicios), None)
    if i is None:
        raise ValueError(f"{nombre}: no se encontró el encabezado {inicios}")
    encabezado = [c.strip() for c in filas[i]]
    while encabezado and not encabezado[-1]:
        encabezado.pop()
    datos = []
    for f in filas[i + 1 :]:
        if not any(c.strip() for c in f) or (f and f[0].strip().startswith(FIN)):
            break
        datos.append([c.strip() for c in f[: len(encabezado)]])
    return pd.DataFrame(datos, columns=encabezado)
