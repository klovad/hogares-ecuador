"""INEC: Canasta Familiar Básica de Consumo (perfil: docs/fuentes/inec_canasta.md).

Un zip mensual con 1.Costo_serie.csv (total nacional desde 1982) y 2.Costo_dominios.csv
(ciudades, regiones y Nacional × rubro del mes). El nombre del zip cambió entre meses
(Tabulados_CFBC_CSV.zip, DECON_01_CFBC_costo_var_nacional_AAAA_MM.zip), así que se descubre
en la página de la canasta. Queda en data/raw/canasta/<AAAA-MM>/.

La CFBC 2026 reemplaza a la CFB de 1982 desde julio de 2026: `version_canasta`.
"""

from __future__ import annotations

import logging
import re
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd
import psycopg

from hogares_ecuador.config.settings import RAW_DIR
from hogares_ecuador.fuentes.base import Archivo, Fuente, ResultadoCarga
from hogares_ecuador.nucleo import descarga, dominios, meta, refresco
from hogares_ecuador.nucleo.carga import upsert_via_temp
from hogares_ecuador.nucleo.reporte import leer_bloque_texto

log = logging.getLogger(__name__)

PAGINA = "https://www.ecuadorencifras.gob.ec/canasta-familiar-basica-de-consumo-cfbc/"
ENLACE = re.compile(
    r'href="([^"]*/canastas/(\d{4})/([a-z]+)/[^"]*CFBC[^"]*\.zip)"', re.I
)
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]  # fmt: skip
INICIO_CFBC = date(2026, 7, 1)
CARPETA = RAW_DIR / "canasta"
REFRESCO = Path(__file__).with_name("refresco.sql")
COLUMNAS = ["anio", "mes", "dominio", "nivel", "codigo_rubro", "descripcion", "version_canasta",
            "costo_usd", "source_file"]  # fmt: skip


def version(anio: int, mes: int) -> str:
    return "CFBC 2026" if date(anio, mes, 1) >= INICIO_CFBC else "CFB 1982"


def _miembro(z: zipfile.ZipFile, sufijo: str) -> str:
    nombre = next((n for n in z.namelist() if n.endswith(sufijo)), None)
    if not nombre:
        raise ValueError(f"{z.filename}: falta {sufijo}")
    return z.read(nombre).decode("utf-8-sig")


def parsear_dominios(texto: str, anio: int, mes: int, source_file: str) -> pd.DataFrame:
    df = leer_bloque_texto(texto, ("Nivel",), "2.Costo_dominios.csv")
    doms = [c for c in df.columns[3:] if c]
    largo = df.melt(
        id_vars=list(df.columns[:3]),
        value_vars=doms,
        var_name="dom",
        value_name="costo",
    )
    largo = largo[largo.costo.str.strip() != ""]
    return pd.DataFrame({
        "anio": anio, "mes": mes, "dominio": largo.dom.map(dominios.codigo),
        "nivel": largo.iloc[:, 0].str.strip(), "codigo_rubro": largo.iloc[:, 1].str.strip(),
        "descripcion": largo.iloc[:, 2].str.strip(), "version_canasta": version(anio, mes),
        "costo_usd": pd.to_numeric(largo.costo), "source_file": source_file,
    })[COLUMNAS]  # fmt: skip


def parsear_serie(texto: str, source_file: str) -> pd.DataFrame:
    df = leer_bloque_texto(texto, ("Periodo",), "1.Costo_serie.csv")
    filas = []
    for _, r in df.iterrows():
        anio = int(r["Periodo"])
        for i, m in enumerate(MESES, start=1):
            v = str(r.get(m.capitalize(), "")).strip()
            if v in ("", "-"):
                continue
            ver = version(anio, i)
            filas.append((anio, i, "NACIONAL", "General", "0",
                          "Costo total CFBC" if ver == "CFBC 2026" else "Costo total CFB", ver,
                          float(v), source_file))  # fmt: skip
    return pd.DataFrame(filas, columns=COLUMNAS)


class InecCanasta(Fuente):
    nombre = "inec_canasta"
    dominio = "hogares"
    descripcion = (
        "INEC costo de la canasta familiar básica por ciudad y rubro (mensual)"
    )

    def descubrir(self, en_disco: bool = False) -> list[Archivo]:
        if en_disco:
            out = []
            for d in sorted(CARPETA.glob("????-??")):
                z = next(iter(sorted(d.glob("*.zip"))), None)
                if z:
                    a, m = map(int, d.name.split("-"))
                    out.append(
                        Archivo(
                            "",
                            "canasta",
                            (pd.Timestamp(a, m, 1) + pd.offsets.MonthEnd(0)).date(),
                            z,
                        )
                    )
            return out
        out = []
        for url, anio, mes in set(ENLACE.findall(descarga.leer_texto(PAGINA))):
            if "bonos" in url.lower() or mes.lower() not in MESES:
                continue
            m = MESES.index(mes.lower()) + 1
            fc = (pd.Timestamp(int(anio), m, 1) + pd.offsets.MonthEnd(0)).date()
            out.append(
                Archivo(
                    url,
                    "canasta",
                    fc,
                    CARPETA / f"{anio}-{m:02d}" / url.rsplit("/", 1)[-1],
                )
            )
        return sorted(out, key=lambda a: a.fecha_corte)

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
            with zipfile.ZipFile(a.destino) as z:
                dom = parsear_dominios(_miembro(z, "2.Costo_dominios.csv"), a.fecha_corte.year,
                                       a.fecha_corte.month, source_file)  # fmt: skip
                serie = parsear_serie(_miembro(z, "1.Costo_serie.csv"), source_file)
            # El total nacional del mes viene en los dos cuadros; manda el de dominios.
            claves = set(
                zip(dom.anio, dom.mes, dom.dominio, dom.nivel, dom.codigo_rubro)
            )
            serie = serie[[k not in claves for k in zip(serie.anio, serie.mes, serie.dominio,
                                                        serie.nivel, serie.codigo_rubro)]]  # fmt: skip
            df = pd.concat([serie, dom], ignore_index=True)
            dominios.registrar(conn, self.nombre, set(df.dominio))
            _, cambiadas = upsert_via_temp(conn, "staging_hogares", "canasta_mes", COLUMNAS,
                                           COLUMNAS[:5] + ["version_canasta"],
                                           ["descripcion", "costo_usd", "source_file"],
                                           df.itertuples(index=False, name=None))  # fmt: skip
            meta.registrar_archivo(conn, source_file, sha, self.nombre, a.tipo_reporte,
                                   a.fecha_corte, len(df), corrida_id)  # fmt: skip
            log.info(
                "%s: %d filas (%d de la serie, %d por dominio)",
                source_file,
                len(df),
                len(serie),
                len(dom),
            )
            res.filas += len(df)
            res.cambiadas += cambiadas
            cargado = True
        if cargado or reprocesar:
            refresco.ejecutar(conn, REFRESCO)
        return res
