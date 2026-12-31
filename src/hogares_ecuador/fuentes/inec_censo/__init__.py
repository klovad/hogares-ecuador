"""INEC: Censo de Población y Vivienda 2022, base cantonal (perfil:
docs/fuentes/inec_censo_2022.md; decisión H6).

Se lee el zip por bloques (la base de personas pesa 4,3 GB sin comprimir) y se cuentan
registros por cantón × área × variable × código literal. No se interpreta ningún código: el
significado viene del diccionario oficial del INEC y del anexo de clasificadores (países), que
se cargan literales en hogares.dim_categoria.
"""

from __future__ import annotations

import logging
import re
import unicodedata
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd
import psycopg
from nucleo_ecuador.carga import upsert_via_temp
from nucleo_ecuador.fuente import Archivo, Fuente, ResultadoCarga

from hogares_ecuador.config.settings import RAW_DIR
from hogares_ecuador.nucleo import descarga, meta, refresco
from hogares_ecuador.nucleo.geografia import Ubicacion, registrar_ubicaciones

log = logging.getLogger(__name__)

URL = "https://www.ecuadorencifras.gob.ec/documentos/web-inec/bd-censo/cantonal/BDD_CPV2022_CANT_CSV.zip"
CENSO = 2022
DESTINO = RAW_DIR / "censo" / str(CENSO) / "BDD_CPV2022_CANT_CSV.zip"
URL_DICCIONARIO = "https://www.ecuadorencifras.gob.ec/documentos/web-inec/dicc-censo/2022/DICCIONARIO_BDD_CANTON.xlsx"
URL_CLASIFICADORES = "https://www.censoecuador.gob.ec/wp-content/uploads/2024/03/6.-ANEXO_CLASIFICADORES_NOMENCLATURAS.xlsx"
VARIABLE_PAIS = "E04"  # el diccionario remite al anexo de clasificadores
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
# La tasa oficial de analfabetismo es de 15 años o más y ANALF se calcula desde los 5.
CRUCE = ("GEDAD", "ANALF")
REFRESCO = Path(__file__).with_name("refresco.sql")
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


def contar(archivo, variables: list[str]) -> tuple[Counter, Counter]:
    """Lee el CSV por bloques y cuenta por (canton, area, variable, codigo) y, si están las dos
    variables de CRUCE, por (canton, area, gedad, analf)."""
    c: Counter = Counter()
    cruce: Counter = Counter()
    for ch in pd.read_csv(archivo, sep=";", dtype=str, keep_default_na=False, chunksize=BLOQUE,
                          encoding="latin-1", usecols=["CANTON", "AUR", *variables]):  # fmt: skip
        ch = ch.apply(lambda s: s.str.strip())
        for (cant, aur), n in ch.groupby(["CANTON", "AUR"]).size().items():
            c[(cant, aur, "_TOTAL", "")] += int(n)
        for v in variables:
            for (cant, aur, cod), n in ch.groupby(["CANTON", "AUR", v]).size().items():
                c[(cant, aur, v, cod)] += int(n)
        if set(CRUCE) <= set(variables):
            for llave, n in ch.groupby(["CANTON", "AUR", *CRUCE]).size().items():
                cruce[llave] += int(n)
    return c, cruce


def _sin_tildes(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)
    )


def catalogo(diccionario: Path) -> dict[tuple[str, str], str]:
    """(variable, código) → descripción literal, solo de las variables que se cargan.

    Las categorías vienen en una celda, una por línea ("1 Pobres", "9999. Se ignora"). Las
    variables numéricas traen además su rango ("0-120"), que no es una categoría.
    """
    cat: dict[tuple[str, str], str] = {}
    hojas = pd.read_excel(diccionario, sheet_name=None, header=None, dtype=str)
    for clave, (_, variables) in VARIABLES.items():
        hoja = next(
            (d for n, d in hojas.items() if _sin_tildes(clave) in _sin_tildes(n)), None
        )
        if hoja is None:
            raise ValueError(f"{diccionario.name}: falta la hoja de {clave}")
        for v in variables:
            if v == VARIABLE_PAIS:
                continue
            filas = hoja[hoja[0].astype(str).str.strip() == v]
            if len(filas) != 1:
                raise ValueError(f"{diccionario.name}: {v} aparece {len(filas)} veces")
            for linea in str(filas.iat[0, 3]).splitlines():
                linea = linea.strip()
                if not linea or re.fullmatch(r"\d+\s*-\s*\d+", linea):
                    continue
                m = re.fullmatch(r"(\d+)\.?\s+(.+)", linea)
                if not m:
                    raise ValueError(
                        f"{diccionario.name}: {v}, línea no reconocida: {linea!r}"
                    )
                if cat.setdefault((v, m[1]), m[2]) != m[2]:
                    raise ValueError(
                        f"{diccionario.name}: {v} {m[1]} tiene dos descripciones"
                    )
    return cat


def paises(clasificadores: Path) -> dict[tuple[str, str], str]:
    """(E04, código de 6 dígitos) → nombre literal, de la hoja PAÍSES del anexo."""
    d = pd.read_excel(clasificadores, sheet_name="PAÍSES", header=None, dtype=str)
    inicio = d.index[d[0].astype(str).str.strip() == "CÓDIGO"]
    if len(inicio) != 1:
        raise ValueError(f"{clasificadores.name}: no se encontró el encabezado CÓDIGO")
    d = d.loc[inicio[0] + 1 :, [0, 1]].dropna()
    cat = {(VARIABLE_PAIS, c.strip()): n.strip() for c, n in d.itertuples(index=False)}
    if len(cat) != len(d) or not all(re.fullmatch(r"\d{6}", c) for _, c in cat):
        raise ValueError(
            f"{clasificadores.name}: códigos de país repetidos o inválidos"
        )
    return cat


CATALOGOS = {"diccionario": catalogo, "clasificadores": paises}


class InecCenso(Fuente):
    nombre = "inec_censo"
    dominio = "hogares"
    descripcion = "INEC Censo 2022: conteos por cantón, área, variable y código"

    def descubrir(self, en_disco: bool = False) -> list[Archivo]:
        archivos = [
            Archivo(
                url,
                tipo,
                date(CENSO, 12, 31),
                DESTINO.with_name(url.rsplit("/", 1)[-1]),
            )
            for url, tipo in [
                (URL_DICCIONARIO, "diccionario"),
                (URL_CLASIFICADORES, "clasificadores"),
                (URL, "cantonal"),
            ]
        ]
        return [a for a in archivos if not en_disco or a.destino.exists()]

    def descargar(self, archivos: list[Archivo]) -> list[Archivo]:
        for a in archivos:
            descarga.bajar(a.url, a.destino, timeout=3600)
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
            if a.tipo_reporte in CATALOGOS:
                cat = CATALOGOS[a.tipo_reporte](a.destino)
                _, cambiadas = upsert_via_temp(conn, "hogares", "dim_categoria",
                                               ["fuente", "variable", "codigo", "descripcion"],
                                               ["fuente", "variable", "codigo"], ["descripcion"],
                                               [(self.nombre, v, c, d) for (v, c), d in cat.items()],
                                               actualiza_fecha=False)  # fmt: skip
                meta.registrar_archivo(conn, source_file, sha, self.nombre, a.tipo_reporte,
                                       a.fecha_corte, len(cat), corrida_id)  # fmt: skip
                log.info("%s: %d categorías", a.destino.name, len(cat))
                res.filas += len(cat)
                res.cambiadas += cambiadas
                cargado = True
                continue
            filas, filas_cruce = [], []
            with zipfile.ZipFile(a.destino) as z:
                for n in z.namelist():
                    clave = next((k for k in VARIABLES if k in n), None)
                    if not clave or not n.lower().endswith(".csv"):
                        continue
                    unidad, variables = VARIABLES[clave]
                    with z.open(n) as f:
                        c, cruce = contar(f, variables)
                    total = sum(v for k, v in c.items() if k[2] == "_TOTAL")
                    log.info(
                        "%s: %d registros, %d celdas",
                        n.rsplit("/", 1)[-1],
                        total,
                        len(c),
                    )
                    filas += [(cant.zfill(4), CENSO, aur, unidad, var, cod, casos, source_file)
                              for (cant, aur, var, cod), casos in c.items()]  # fmt: skip
                    filas_cruce += [(cant.zfill(4), CENSO, aur, gedad, analf, casos, source_file)
                                    for (cant, aur, gedad, analf), casos in cruce.items()]  # fmt: skip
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
            cols = [
                "ubicacion_id",
                "censo",
                "area",
                "gedad",
                "analf",
                "casos_n",
                "source_file",
            ]
            _, cruce_cambiadas = upsert_via_temp(conn, "hogares", "fact_censo_canton_analfabetismo", cols, cols[:5],
                                                 cols[5:], [(ids[f[0]], *f[1:]) for f in filas_cruce],
                                                 actualiza_fecha=False)  # fmt: skip
            meta.registrar_archivo(
                conn,
                source_file,
                sha,
                self.nombre,
                a.tipo_reporte,
                a.fecha_corte,
                len(df) + len(filas_cruce),
                corrida_id,
            )
            res.filas += len(df) + len(filas_cruce)
            res.cambiadas += cambiadas + cruce_cambiadas
            cargado = True
        if cargado:
            refresco.ejecutar(conn, REFRESCO)
        return res
