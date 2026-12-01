"""Parsers del IPC del INEC, base julio 2025 – junio 2026 = 100 (perfil: docs/fuentes/inec_ipc.md)."""

from __future__ import annotations

import io
import re
import zipfile

import pandas as pd

from hogares_ecuador.nucleo import dominios
from hogares_ecuador.nucleo.reporte import leer_bloque_texto

MES_ABREV = {m: i for i, m in enumerate(
    ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"], start=1)}  # fmt: skip
MES_NOMBRE = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
              "Septiembre", "Octubre", "Noviembre", "Diciembre"]  # fmt: skip
PADRE_POR_LARGO = {2: 1, 3: 2, 4: 3, 5: 4, 7: 5}
COLUMNAS_INDICE = ["serie", "anio", "mes", "dominio", "codigo_ccif", "nivel", "descripcion",
                   "indice", "source_file"]  # fmt: skip


def nivel(n: str) -> str:
    n = str(n).strip()
    return n[:1].upper() + n[1:].lower()


def codigo(c: str) -> str:
    c = str(c).strip()
    return "0" if c.lower() in ("total", "0", "gasto total") else c


def padre(c: str) -> str | None:
    if c == "0":
        return None
    largo = PADRE_POR_LARGO.get(len(c))
    if largo is None:
        raise ValueError(f"Código CCIF con largo inesperado: {c}")
    return "0" if largo == 1 else c[:largo]


def _fila(df: pd.DataFrame, texto: str) -> int:
    for i in range(min(len(df), 30)):
        if str(df.iat[i, 0]).strip().startswith(texto):
            return i
    raise ValueError(f"No se encontró la fila que empieza con {texto!r}")


def estructura(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(árbol CCIF, ponderaciones en largo). La fila 'Gasto total' es el código 0."""
    h = _fila(df, "Código CCIF")
    doms = [str(x).strip() for x in df.iloc[h, 3:].tolist()]
    total = df.iloc[h - 1]
    filas = [["0", "General", "Índice general", *total.iloc[3:].tolist()]]
    for _, r in df.iloc[h + 1 :].iterrows():
        if pd.isna(r.iloc[0]) or pd.isna(r.iloc[1]):
            continue
        filas.append(
            [
                codigo(r.iloc[0]),
                nivel(r.iloc[1]),
                str(r.iloc[2]).strip(),
                *r.iloc[3:].tolist(),
            ]
        )
    t = pd.DataFrame(filas, columns=["codigo", "nivel", "descripcion", *doms])
    arbol = t[["codigo", "nivel", "descripcion"]].copy()
    arbol["codigo_padre"] = arbol.codigo.map(padre)
    pond = t.melt(id_vars=["codigo", "nivel", "descripcion"], value_vars=doms, var_name="dom",
                  value_name="ponderacion")  # fmt: skip
    pond["dominio"] = pond.dom.map(dominios.codigo)
    pond["ponderacion"] = pd.to_numeric(pond.ponderacion)
    if arbol.codigo.duplicated().any():
        raise ValueError("Estructura de la canasta: códigos CCIF repetidos")
    return arbol, pond.drop(columns="dom")


def clasificacion(df: pd.DataFrame) -> pd.DataFrame:
    h = _fila(df, "Código CCIF")
    d = df.iloc[h + 1 :, :7].dropna(subset=[0])
    d.columns = [
        "codigo",
        "descripcion",
        "ponderacion",
        "alimento",
        "iva",
        "bien_servicio",
        "combustible",
    ]
    d["codigo"] = d.codigo.map(codigo)
    d = d[d.codigo.str.fullmatch(r"\d+")]  # descarta notas al pie
    return d[["codigo", "alimento", "iva", "bien_servicio", "combustible"]].apply(
        lambda c: c.str.strip()
    )


def empalme(df: pd.DataFrame) -> pd.DataFrame:
    h = _fila(df, "Código CCIF 1999")
    doms = [str(x).strip() for x in df.iloc[h, 3:].tolist() if isinstance(x, str)]
    d = df.iloc[h + 1 :, : 3 + len(doms)].dropna(subset=[1])
    d.columns = ["codigo_1999", "codigo_2018", "descripcion", *doms]
    d = d.melt(
        id_vars=["codigo_1999", "codigo_2018", "descripcion"],
        var_name="dom",
        value_name="coeficiente",
    )
    d = d.dropna(subset=["coeficiente"])
    d["codigo_1999"] = d.codigo_1999.map(codigo)
    d["codigo_2018"] = d.codigo_2018.map(codigo)
    d["dominio"] = d.dom.map(dominios.codigo)
    d["coeficiente"] = pd.to_numeric(d.coeficiente)
    return d[["codigo_1999", "codigo_2018", "dominio", "coeficiente"]]


def _mes_columna(c: str) -> tuple[int, int] | None:
    m = re.fullmatch(r"([a-z]{3})-(\d{2})", c.strip().lower())
    if not m or m.group(1) not in MES_ABREV:
        return None
    return 2000 + int(m.group(2)), MES_ABREV[m.group(1)]


def indices_ccif(
    texto: str, serie: str, dominio_literal: str, source_file: str
) -> pd.DataFrame:
    """Cuadros por CCIF en formato ancho (DECON_02 y series empalmadas DECON_05)."""
    df = leer_bloque_texto(texto, ("Nivel",), source_file)
    meses = {c: _mes_columna(c) for c in df.columns if _mes_columna(c)}
    largo = df.melt(id_vars=["Nivel", "CCIF", "Descripción CCIF"], value_vars=list(meses),
                    var_name="col", value_name="indice")  # fmt: skip
    largo = largo[largo.indice.str.strip() != ""]
    return pd.DataFrame({
        "serie": serie, "anio": largo.col.map(lambda c: meses[c][0]),
        "mes": largo.col.map(lambda c: meses[c][1]), "dominio": dominios.codigo(dominio_literal),
        "codigo_ccif": largo.CCIF.map(codigo), "nivel": largo.Nivel.map(nivel),
        "descripcion": largo["Descripción CCIF"], "indice": pd.to_numeric(largo.indice),
        "source_file": source_file,
    })[COLUMNAS_INDICE]  # fmt: skip


def general_historica(texto: str, source_file: str) -> pd.DataFrame:
    df = leer_bloque_texto(texto, ("Periodo",), source_file)
    filas = []
    for _, r in df.iterrows():
        for i, m in enumerate(MES_NOMBRE, start=1):
            v = str(r.get(m, "")).strip()
            if v and v != "-":
                filas.append(("GENERAL_HISTORICA", int(r["Periodo"]), i, "NACIONAL", "0", "General",
                              "Índice general", float(v), source_file))  # fmt: skip
    return pd.DataFrame(filas, columns=COLUMNAS_INDICE)


def incidencias(texto: str, source_file: str) -> pd.DataFrame:
    df = leer_bloque_texto(texto, ("Nivel",), source_file)
    meses = {c: _mes_columna(c) for c in df.columns if _mes_columna(c)}
    largo = df.melt(
        id_vars=["Nivel", "CCIF"],
        value_vars=list(meses),
        var_name="col",
        value_name="v",
    )
    largo = largo[largo.v.str.strip() != ""]
    return pd.DataFrame({"anio": largo.col.map(lambda c: meses[c][0]),
                         "mes": largo.col.map(lambda c: meses[c][1]),
                         "codigo_ccif": largo.CCIF.map(codigo),
                         "incidencia_pct": pd.to_numeric(largo.v)})  # fmt: skip


def zips_anidados(z: zipfile.ZipFile):
    """Recorre (ruta, texto) de todos los CSV de un zip, abriendo los zips anidados."""
    for n in z.namelist():
        if n.lower().endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(z.read(n))) as interno:
                yield from zips_anidados(interno)
        elif n.lower().endswith(".csv"):
            yield n, z.read(n).decode("utf-8-sig")


def dominio_de_ruta(ruta: str) -> str:
    carpeta = ruta.replace("\\", "/").rstrip("/").split("/")[-2]
    m = re.search(r"ind_var_(?:emp_)?(.+?)_CCIF", carpeta)
    if not m:
        raise ValueError(f"No se reconoce el dominio en {ruta}")
    return m.group(1).replace(".", " ")
