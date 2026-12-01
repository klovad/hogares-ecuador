"""Normalización de texto para el matching de nombres entre fuentes."""

import re
import unicodedata


def normalizar_nombre(nombre: str) -> str:
    """Mayúsculas, sin tildes ni signos, con espacios simples.

    La Ñ se conserva como N (igual que los nombres sin tilde de SRI y Superbancos):
    'CAÑAR' y 'CANAR' deben resolver al mismo código. Los paréntesis y su contenido se
    mantienen: 'JUVAL (CAÑAR-CHIMBORAZO)' → 'JUVAL CANAR CHIMBORAZO'.
    """
    sin_tildes = (
        unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    )
    solo_alfanum = re.sub(r"[^A-Z0-9]+", " ", sin_tildes.upper())
    return " ".join(solo_alfanum.split())
