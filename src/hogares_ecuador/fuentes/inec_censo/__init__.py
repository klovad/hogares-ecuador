"""INEC: Censo de Población y Vivienda 2022, base cantonal (perfil:
docs/fuentes/inec_censo_2022.md; decisión H6).

Se lee el zip por bloques (la base de personas pesa 4,3 GB sin comprimir) y se cuentan
registros por cantón × área × variable × código literal. No se interpreta ningún código: el
significado viene del diccionario oficial del INEC.
"""

from __future__ import annotations

import logging
import zipfile
from collections import Counter
from datetime import date

import pandas as pd
import psycopg

from hogares_ecuador.config.settings import RAW_DIR
from hogares_ecuador.fuentes.base import Archivo, Fuente, ResultadoCarga
from hogares_ecuador.nucleo import descarga, meta
from hogares_ecuador.nucleo.carga import upsert_via_temp
from hogares_ecuador.nucleo.geografia import Ubicacion, registrar_ubicaciones

log = logging.getLogger(__name__)

URL = "https://www.ecuadorencifras.gob.ec/documentos/web-inec/bd-censo/cantonal/BDD_CPV2022_CANT_CSV.zip"
CENSO = 2022
DESTINO = RAW_DIR / "censo" / str(CENSO) / "BDD_CPV2022_CANT_CSV.zip"
# fragmento del nombre del CSV → (unidad, variables a contar)
VARIABLES = {
    "Población": (
        "PERSONA",
        [
            "P02",
            "P03",
            "GEDAD",
            "ETAEDAD",
            "NBI",
            "CONDACT",
            "RAMA1",
            "GRUPO1",
            "ANALF",
            "P11R",
        ],
    ),
    "Hogar": ("HOGAR", ["NBI", "TIPO_HOGAR", "H01R", "HAC"]),
    "Vivienda": ("VIVIENDA", ["V01", "V0201R", "DEF_HAB"]),
    "Emigracion": ("EMIGRANTE", ["E01", "E02", "E04"]),
    "Mortalidad": ("FALLECIDO", ["M03", "M04"]),
}
COLUMNAS = [
    "ubicacion_codigo",
    "censo",
    "area",
    "unidad",
    "variable",
    "codigo",
    "casos_n",
    "source_file",
]
BLOQUE = 1_000_000


def contar(archivo, unidad: str, variables: list[str]) -> Counter:
    """Counter[(canton, area, variable, codigo)] leyendo el CSV por bloques."""
    c: Counter = Counter()
    for ch in pd.read_csv(archivo, sep=";", dtype=str, keep_default_na=False, chunksize=BLOQUE,
                          encoding="latin-1", usecols=["CANTON", "AUR", *variables]):  # fmt: skip
        ch = ch.apply(lambda s: s.str.strip())
        for (cant, aur), n in ch.groupby(["CANTON", "AUR"]).size().items():
            c[(cant, aur, "_TOTAL", "")] += int(n)
        for v in variables:
            for (cant, aur, cod), n in ch.groupby(["CANTON", "AUR", v]).size().items():
                c[(cant, aur, v, cod)] += int(n)
    return c


class InecCenso(Fuente):
    nombre = "inec_censo"
    dominio = "hogares"
    descripcion = "INEC Censo 2022: conteos por cantón, área, variable y código"

    def descubrir(self, en_disco: bool = False) -> list[Archivo]:
        a = Archivo(URL, "cantonal", date(CENSO, 12, 31), DESTINO)
        return [a] if not en_disco or DESTINO.exists() else []

    def descargar(self, archivos: list[Archivo]) -> list[Archivo]:
        for a in archivos:
            descarga.bajar(a.url, a.destino, timeout=3600)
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
            filas = []
            with zipfile.ZipFile(a.destino) as z:
                for n in z.namelist():
                    clave = next((k for k in VARIABLES if k in n), None)
                    if not clave or not n.lower().endswith(".csv"):
                        continue
                    unidad, variables = VARIABLES[clave]
                    with z.open(n) as f:
                        c = contar(f, unidad, variables)
                    total = sum(v for k, v in c.items() if k[2] == "_TOTAL")
                    log.info(
                        "%s: %d registros, %d celdas",
                        n.rsplit("/", 1)[-1],
                        total,
                        len(c),
                    )
                    filas += [(cant.zfill(4), CENSO, aur, unidad, var, cod, casos, source_file)
                              for (cant, aur, var, cod), casos in c.items()]  # fmt: skip
            df = pd.DataFrame(filas, columns=COLUMNAS)
            registrar_ubicaciones(
                conn,
                self.nombre,
                (Ubicacion("CANTON", c) for c in set(df.ubicacion_codigo)),
            )
            ids = dict(conn.execute(
                "SELECT codigo_reportado, ubicacion_id FROM hogares.dim_ubicacion_reportada"
                " WHERE fuente = %s AND nivel = 'CANTON'", (self.nombre,)).fetchall())  # fmt: skip
            df["ubicacion_id"] = df.ubicacion_codigo.map(ids)
            cols = [
                "ubicacion_id",
                "censo",
                "area",
                "unidad",
                "variable",
                "codigo",
                "casos_n",
                "source_file",
            ]
            _, cambiadas = upsert_via_temp(conn, "hogares", "fact_censo_canton_variable", cols, cols[:6],
                                           ["casos_n", "source_file"], df[cols].itertuples(index=False, name=None),
                                           actualiza_fecha=False)  # fmt: skip
            meta.registrar_archivo(
                conn,
                source_file,
                sha,
                self.nombre,
                a.tipo_reporte,
                a.fecha_corte,
                len(df),
                corrida_id,
            )
            res.filas += len(df)
            res.cambiadas += cambiadas
        return res
