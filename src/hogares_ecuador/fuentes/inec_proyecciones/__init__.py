"""INEC: estimaciones y proyecciones de población por cantón (perfil:
docs/fuentes/inec_proyecciones.md).

El enlace se descubre en la página /proyecciones-poblacionales/; la revisión sale de la
carpeta (`revision_2024_areas` → 2024). El archivo queda en
data/raw/proyecciones/rev<revisión>/.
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
from hogares_ecuador.fuentes.inec_proyecciones import parser as p
from hogares_ecuador.nucleo import descarga, meta, refresco
from hogares_ecuador.nucleo.carga import upsert_via_temp
from hogares_ecuador.nucleo.geografia import Ubicacion, registrar_ubicaciones

log = logging.getLogger(__name__)

PAGINA = "https://www.ecuadorencifras.gob.ec/proyecciones-poblacionales/"
PATRON = re.compile(
    r'href="([^"]*revision_(\d{4})[^"]*/Tabulados_Estimacion_Proyeccion[^"]*\.xlsx)"'
)
CARPETA = RAW_DIR / "proyecciones"
REFRESCO = Path(__file__).with_name("refresco.sql")


class InecProyecciones(Fuente):
    nombre = "inec_proyecciones"
    dominio = "hogares"
    descripcion = "INEC población estimada y proyectada por cantón, edad, área y sexo"

    def descubrir(self, en_disco: bool = False) -> list[Archivo]:
        if en_disco:
            return [
                Archivo("", "poblacion", date(int(r.parent.name[3:]), 12, 31), r)
                for r in sorted(
                    CARPETA.glob("rev????/Tabulados_Estimacion_Proyeccion*.xlsx")
                )
            ][-1:]
        html = descarga.leer_texto(PAGINA)
        hallados = PATRON.findall(html)
        if not hallados:
            raise ValueError(f"{PAGINA}: no se encontró el enlace a las proyecciones")
        url, rev = max(hallados, key=lambda x: x[1])
        destino = CARPETA / f"rev{rev}" / url.rsplit("/", 1)[-1]
        return [Archivo(url, "poblacion", date(int(rev), 12, 31), destino)]

    def descargar(self, archivos: list[Archivo]) -> list[Archivo]:
        for a in archivos:
            descarga.bajar(a.url, a.destino)
        return [a for a in archivos if a.destino.exists()]

    def cargar(self, conn: psycopg.Connection, archivos: list[Archivo], corrida_id: int,
               reprocesar: bool = False) -> ResultadoCarga:  # fmt: skip
        res = ResultadoCarga()
        for a in archivos:
            source_file = meta.ruta_relativa(a.destino)
            sha = meta.sha256_archivo(a.destino)
            if not reprocesar and meta.ya_cargado(conn, source_file, sha):
                log.info("%s ya cargado, se omite", source_file)
                continue
            revision = a.destino.parent.name[3:]
            hoja = pd.read_excel(a.destino, sheet_name=p.HOJA, header=None, dtype=str)
            df = p.parsear(hoja, revision, source_file)
            log.info(
                "%s: %d filas, %d cantones",
                a.destino.name,
                len(df),
                df.codigo_canton.nunique(),
            )
            n, sin = registrar_ubicaciones(conn, self.nombre, (
                Ubicacion("CANTON", c, n) for c, n in
                df[["codigo_canton", "canton_nombre"]].drop_duplicates().itertuples(index=False)))  # fmt: skip
            if sin:
                res.avisos.append(f"{sin} de {n} cantones sin equivalente en la DPA")
            _, cambiadas = upsert_via_temp(
                conn, "staging_hogares", "poblacion_proyeccion", p.COLUMNAS,
                ["revision", "codigo_canton", "anio", "area", "sexo", "edad"],
                ["canton_nombre", "tipo_cifra", "poblacion_n", "source_file"],
                df.itertuples(index=False, name=None))  # fmt: skip
            meta.registrar_archivo(conn, source_file, sha, self.nombre, a.tipo_reporte,
                                   a.fecha_corte, len(df), corrida_id)  # fmt: skip
            refresco.ejecutar(conn, REFRESCO)
            res.filas += len(df)
            res.cambiadas += cambiadas
        return res
