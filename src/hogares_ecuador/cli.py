"""Línea de comandos: `uv run hogares-ecuador <etapa>` (etapas en nucleo_ecuador.cli)."""

import sys

from nucleo_ecuador.cli import crear_main

from hogares_ecuador.config.settings import DOMINIO
from hogares_ecuador.fuentes import FUENTES

# Sin etapa `refrescar`: hay fuentes cuyo paso a consumo depende del archivo leído.
main = crear_main(DOMINIO, FUENTES, con_refrescar=False)

if __name__ == "__main__":
    sys.exit(main())
