"""Parser del cuadro 4.2.2 de la IEM del BCE (perfil: docs/fuentes/bce_iem_salarios.md).

Encabezado: la fila cuyo primer campo empieza con "Período". Las columnas se identifican
por nombre ("unificad", "décimo terc", "décimo cuart", "proceso", "TOTAL"); el año va en la
columna 0 solo en el primer mes de cada año; el mes en la columna 1, a veces con la marca
de la nota al pie que respalda ese año ("Enero (2)").

Las notas "(n) Salario Básico Unificado, Registro Oficial # ... de DD de <mes> de AAAA" se
asignan a un año así: si una celda de mes del año Y trae la marca (n), la nota n es de Y;
si no hay marca, por la fecha de publicación (diciembre → año siguiente; enero o febrero
→ ese año), y solo si ese año aparece en la edición.
"""

from __future__ import annotations

import re
import unicodedata

import pandas as pd

MESES = {m: i for i, m in enumerate(
    ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
     "septiembre", "octubre", "noviembre", "diciembre"], start=1)}  # fmt: skip
COLUMNAS = ["anio", "mes", "edicion_iem", "sbu_usd", "decimo_tercero_usd", "decimo_cuarto_usd",
            "componentes_proceso_usd", "total_usd", "registro_oficial", "source_file"]  # fmt: skip
NOTA = re.compile(
    r"\((\d+)\)\s*Salario B[aá]sico Unificado,\s*(.+?\bde\s+(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4}))",
    re.I,
)


def _sin_tildes(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def _columnas(encabezado: list[str]) -> dict[str, int]:
    out = {}
    for i, h in enumerate(encabezado):
        t = _sin_tildes(str(h))
        if "unificad" in t and "sbu" not in out:
            out["sbu"] = i
        elif "cimo terc" in t:
            out["d13"] = i
        elif "cimo cuart" in t:
            out["d14"] = i
        elif "proceso" in t:
            out["proc"] = i
        elif t.strip() == "total":
            out["total"] = i
    if "sbu" not in out or "total" not in out:
        raise ValueError(f"Cuadro 4.2.2: columnas no reconocidas en {encabezado}")
    return out


def _num(v) -> float | None:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    s = re.sub(r"\(\d+\)", "", str(v)).strip()
    if not s or s in ("-", "nan"):
        return None
    return float(s)


def notas(df: pd.DataFrame) -> dict[int, str]:
    texto = " ".join(str(x) for x in df.iloc[:, 0].dropna())
    return {
        int(m.group(1)): m.group(2).strip().rstrip(".") for m in NOTA.finditer(texto)
    }


def parsear(df: pd.DataFrame, edicion: int, source_file: str) -> pd.DataFrame:
    h = next(
        i
        for i in range(len(df))
        if _sin_tildes(str(df.iat[i, 0])).strip().startswith("periodo")
    )
    col = _columnas([str(x) for x in df.iloc[h].tolist()])
    filas, anio, marcas = [], None, {}
    for i in range(h + 1, len(df)):
        a, m = df.iat[i, 0], df.iat[i, 1]
        if isinstance(a, str) and re.fullmatch(r"\d{4}(\.0)?", a.strip()):
            anio = int(float(a))
        if anio is None or not isinstance(m, str):
            continue
        nombre_mes = _sin_tildes(re.sub(r"\(.*?\)", "", m)).strip()
        if nombre_mes not in MESES:
            continue
        for celda in df.iloc[i, 1:].tolist():
            for n in re.findall(r"\((\d+)\)", str(celda)):
                marcas[int(n)] = anio
        sbu = _num(df.iat[i, col["sbu"]])
        if sbu is None:
            continue
        filas.append({
            "anio": anio, "mes": MESES[nombre_mes], "edicion_iem": edicion, "sbu_usd": sbu,
            "decimo_tercero_usd": _num(df.iat[i, col["d13"]]) if "d13" in col else None,
            "decimo_cuarto_usd": _num(df.iat[i, col["d14"]]) if "d14" in col else None,
            "componentes_proceso_usd": _num(df.iat[i, col["proc"]]) if "proc" in col else None,
            "total_usd": _num(df.iat[i, col["total"]]), "source_file": source_file,
        })  # fmt: skip
    out = pd.DataFrame(filas)
    if out.empty:
        raise ValueError(f"{source_file}: no se leyó ningún mes")
    anios = set(out.anio)
    ro: dict[int, str] = {}
    for n, texto in notas(df).items():
        if n in marcas:
            ro[marcas[n]] = texto
            continue
        m = NOTA.search(f"({n}) Salario Básico Unificado, {texto}")
        mes_nota, anio_nota = MESES.get(_sin_tildes(m.group(4))), int(m.group(5))
        destino = anio_nota + 1 if mes_nota == 12 else anio_nota
        if destino in anios and destino not in ro:
            ro[destino] = texto
    out["registro_oficial"] = out.anio.map(ro)
    if out.duplicated(["anio", "mes"]).any():
        raise ValueError(f"{source_file}: meses repetidos")
    return out[COLUMNAS]
