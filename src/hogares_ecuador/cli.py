"""Interfaz de línea de comandos.

Uso (con uv):
    uv run hogares-ecuador fuentes                         # lista las fuentes registradas
    uv run hogares-ecuador migrate                         # aplica sql/ pendientes
    uv run hogares-ecuador actualizar [--fuentes remesas]      # descarga lo nuevo y carga
    uv run hogares-ecuador actualizar --sin-descarga          # carga lo ya descargado
    uv run hogares-ecuador actualizar --sin-descarga --reprocesar   # recarga aunque ya esté cargado

Códigos de salida, como en benchmark-bancos: 0 OK; 1 error; 2 terminó con errores;
75 otra corrida en curso.
"""

import argparse
import logging
import sys
from pathlib import Path

from hogares_ecuador.fuentes import FUENTES


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hogares-ecuador")
    sub = parser.add_subparsers(dest="etapa", required=True)
    sub.add_parser("fuentes", help="lista las fuentes registradas")
    mig = sub.add_parser("migrate", help="aplica las migraciones pendientes de sql/")
    mig.add_argument("--status", action="store_true", help="solo informa, no aplica")
    act = sub.add_parser("actualizar", help="descarga y carga lo nuevo")
    act.add_argument("--fuentes", nargs="+", choices=sorted(FUENTES) or None)
    act.add_argument(
        "--sin-descarga",
        action="store_true",
        help="carga el último corte ya descargado en data/raw, sin consultar la fuente",
    )
    act.add_argument(
        "--log-file",
        type=Path,
        help="además de la consola, escribe el log a este archivo (UTF-8); lo usa scripts/actualizar.ps1",
    )
    act.add_argument(
        "--reprocesar",
        action="store_true",
        help="vuelve a cargar archivos ya registrados en meta_hogares.source_files",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.etapa == "fuentes":
        if not FUENTES:
            print("Sin fuentes registradas todavía (ver docs/roadmap.md).")
        for nombre, cls in FUENTES.items():
            print(f"{nombre:<16} {cls.dominio:<10} {cls.descripcion}")
        return 0
    if args.etapa in ("migrate", "actualizar"):
        manejadores: list[logging.Handler] = [logging.StreamHandler()]
        if getattr(args, "log_file", None):
            args.log_file.parent.mkdir(parents=True, exist_ok=True)
            manejadores.append(logging.FileHandler(args.log_file, encoding="utf-8"))
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
            handlers=manejadores,
        )
    if args.etapa == "migrate":
        from hogares_ecuador.migrate import migrate

        return migrate(solo_estado=args.status)
    from hogares_ecuador.orquestacion import actualizar

    return actualizar(
        args.fuentes, descargar=not args.sin_descarga, reprocesar=args.reprocesar
    )


if __name__ == "__main__":
    sys.exit(main())
