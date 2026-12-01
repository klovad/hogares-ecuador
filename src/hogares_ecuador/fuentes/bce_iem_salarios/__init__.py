"""BCE: IEM cuadro 4.2.2, SBU y componentes salariales (perfil:
docs/fuentes/bce_iem_salarios.md; decisión H7).

Cada edición mensual de la IEM trae solo ~5 años. Se descargan la última edición y la de
octubre de cada año desde `PRIMER_ANIO`, y cada mes se publica desde la edición más
reciente que lo contiene. Los archivos quedan en data/raw/bce_iem/m<edición>/.
"""

from __future__ import annotations

import logging
import re
from datetime import date
from pathlib import Path

import pandas as pd
import psycopg

from hogares_ecuador.config.settings import RAW_DIR
from hogares_ecuador.fuentes.base import Archivo, Fuente, ResultadoCarga
from hogares_ecuador.fuentes.bce_iem_salarios import parser as p
from hogares_ecuador.nucleo import descarga, meta, refresco
from hogares_ecuador.nucleo.carga import upsert_via_temp

log = logging.getLogger(__name__)

INDICE = "https://contenido.bce.fin.ec/iem-publicaciones/"
BASE = "https://contenido.bce.fin.ec/documentos/PublicacionesNotas/Catalogo/IEMensual/m{n}/"
NOMBRES = ("IEM-422-e.xlsx", "IEM-422.xlsx", "IEM-422-e.xls", "IEM-422.xls")
EDICION = re.compile(r"Indices/m(\d{4})(\d{2})(\d{4})\.html?")
PRIMER_ANIO = 2006
CARPETA = RAW_DIR / "bce_iem"
REFRESCO = Path(__file__).with_name("refresco.sql")


class BceIemSalarios(Fuente):
    nombre = "bce_iem_salarios"
    dominio = "hogares"
    descripcion = "BCE IEM 4.2.2: SBU y componentes salariales (mensual)"

    def descubrir(self, en_disco: bool = False) -> list[Archivo]:
        if en_disco:
            out = []
            for d in sorted(CARPETA.glob("m????")):
                r = next((d / n for n in NOMBRES if (d / n).exists()), None)
                if r:
                    out.append(Archivo("", "cuadro_422", date.today(), r))
            return out
        html = descarga.leer_texto(INDICE)
        ediciones = {(int(a), int(m)): int(n) for n, m, a in EDICION.findall(html)}
        if not ediciones:
            raise ValueError(f"{INDICE}: no se encontraron ediciones")
        ultima = max(ediciones)
        elegidas = {ultima} | {
            k for k in ediciones if k[1] == 10 and k[0] >= PRIMER_ANIO
        }
        out = []
        for anio, mes in sorted(elegidas):
            n = ediciones[(anio, mes)]
            fc = (pd.Timestamp(anio, mes, 1) + pd.offsets.MonthEnd(0)).date()
            for nombre in NOMBRES:
                destino = CARPETA / f"m{n}" / nombre
                if destino.exists() or descarga.existe(BASE.format(n=n) + nombre):
                    out.append(
                        Archivo(BASE.format(n=n) + nombre, "cuadro_422", fc, destino)
                    )
                    break
            else:
                log.warning("Edición m%d sin cuadro 4.2.2", n)
        return out

    def descargar(self, archivos: list[Archivo]) -> list[Archivo]:
        for a in archivos:
            descarga.bajar(a.url, a.destino)
        return [a for a in archivos if a.destino.exists()]

    def cargar(self, conn: psycopg.Connection, archivos: list[Archivo], corrida_id: int,
               reprocesar: bool = False) -> ResultadoCarga:  # fmt: skip
        res = ResultadoCarga()
        cargado = False
        for a in archivos:
            source_file = meta.ruta_relativa(a.destino)
            sha = meta.sha256_archivo(a.destino)
            if not reprocesar and meta.ya_cargado(conn, source_file, sha):
                log.info("%s ya cargado, se omite", source_file)
                continue
            edicion = int(a.destino.parent.name[1:])
            df = pd.read_excel(a.destino, header=None, dtype=str)
            out = p.parsear(df, edicion, source_file)
            log.info(
                "%s: %d meses (%d–%d)",
                source_file,
                len(out),
                out.anio.min(),
                out.anio.max(),
            )
            _, cambiadas = upsert_via_temp(conn, "staging_hogares", "salario_mes", p.COLUMNAS,
                                           ["anio", "mes", "edicion_iem"],
                                           [c for c in p.COLUMNAS if c not in ("anio", "mes", "edicion_iem")],
                                           out.itertuples(index=False, name=None))  # fmt: skip
            meta.registrar_archivo(conn, source_file, sha, self.nombre, a.tipo_reporte,
                                   a.fecha_corte, len(out), corrida_id)  # fmt: skip
            res.filas += len(out)
            res.cambiadas += cambiadas
            cargado = True
        if cargado or reprocesar:
            refresco.ejecutar(conn, REFRESCO)
        return res
