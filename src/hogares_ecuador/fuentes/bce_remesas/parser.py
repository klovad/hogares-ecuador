"""Parser de los CSV de remesas del BCE (perfil: docs/fuentes/bce_remesas.md).

UTF-8 con BOM, separador `|`, coma decimal. Las filas que no se pueden tipar van a
rechazo con la fila original; el resto se publica tal cual (literales sin traducir).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from hogares_ecuador.fuentes.base import Rechazo

ENCABEZADO_UBICACION = [
    "anio", "mes", "trimestre", "descr_tipo_operacion", "descr_tipo_transaccion",
    "descr_tipo_entidad", "descr_continente", "cod_pais", "descr_pais", "descr_region",
    "cod_provincia", "descr_provincia", "cod_canton", "descr_canton", "cod_parroquia",
    "descr_parroquia", "descr_sector", "monto_USD", "numero_giros",
]  # fmt: skip
ENCABEZADO_ENTIDAD = [
    "anio", "mes", "trimestre", "descr_tipo_transaccion", "descr_tipo_entidad",
    "descr_entidad", "monto_USD", "numero_giros",
]  # fmt: skip
COLUMNAS_UBICACION = [
    "anio", "mes", "tipo_transaccion", "tipo_entidad", "continente", "codigo_pais", "pais",
    "region", "codigo_canton", "canton_nombre", "codigo_parroquia", "parroquia_nombre",
    "sector", "monto_usd", "giros_n", "source_file",
]  # fmt: skip
COLUMNAS_ENTIDAD = [
    "anio", "mes", "tipo_transaccion", "tipo_entidad", "entidad", "monto_usd", "giros_n",
    "source_file",
]  # fmt: skip


def leer(ruta: Path, encabezado: list[str]) -> pd.DataFrame:
    df = pd.read_csv(
        ruta, sep="|", dtype=str, encoding="utf-8-sig", keep_default_na=False
    )
    if list(df.columns) != encabezado:
        raise ValueError(f"{ruta.name}: encabezado inesperado {list(df.columns)}")
    if df.apply(lambda c: c.str.contains("�", regex=False)).any().any():
        raise ValueError(f"{ruta.name}: caracteres U+FFFD (codificación dañada)")
    return df.apply(lambda c: c.str.strip())


def _tipar(
    df: pd.DataFrame, source_file: str, tipo: str
) -> tuple[pd.DataFrame, list[Rechazo]]:
    out = df.copy()
    out["monto_usd"] = pd.to_numeric(
        df.monto_USD.str.replace(",", "."), errors="coerce"
    )
    out["giros_n"] = pd.to_numeric(df.numero_giros, errors="coerce")
    out["anio_n"] = pd.to_numeric(df.anio, errors="coerce")
    out["mes_n"] = pd.to_numeric(df.mes, errors="coerce")
    malas = out[["monto_usd", "giros_n", "anio_n", "mes_n"]].isna().any(axis=1) | (
        out.monto_usd < 0
    )
    rech = [Rechazo(source_file, int(i) + 1, "VALOR_NO_NUMERICO", "monto, giros, año o mes",
                    df.loc[i].to_dict(), tipo) for i in out.index[malas]]  # fmt: skip
    out = out[~malas]
    out["anio"] = out.anio_n.astype(int)
    out["mes"] = out.mes_n.astype(int)
    out["giros_n"] = out.giros_n.astype(int)
    out["source_file"] = source_file
    return out, rech


def parsear_ubicacion(
    df: pd.DataFrame, source_file: str
) -> tuple[pd.DataFrame, list[Rechazo]]:
    out, rech = _tipar(df, source_file, "ubicacion")
    out = out.rename(columns={
        "descr_tipo_transaccion": "tipo_transaccion", "descr_tipo_entidad": "tipo_entidad",
        "descr_continente": "continente", "cod_pais": "codigo_pais", "descr_pais": "pais",
        "descr_region": "region", "cod_canton": "codigo_canton", "descr_canton": "canton_nombre",
        "cod_parroquia": "codigo_parroquia", "descr_parroquia": "parroquia_nombre",
        "descr_sector": "sector"})  # fmt: skip
    out["codigo_pais"] = out.codigo_pais.str.zfill(3)
    out["codigo_canton"] = out.codigo_canton.str.zfill(4)
    out["codigo_parroquia"] = out.codigo_parroquia.str.zfill(6)
    llave = [
        "anio",
        "mes",
        "tipo_transaccion",
        "tipo_entidad",
        "codigo_pais",
        "codigo_parroquia",
        "sector",
    ]
    dup = out.duplicated(llave, keep=False)
    if dup.any():
        raise ValueError(
            f"{source_file}: {int(dup.sum())} filas repiten el grano {llave}"
        )
    return out[COLUMNAS_UBICACION], rech


def parsear_entidad(
    df: pd.DataFrame, source_file: str
) -> tuple[pd.DataFrame, list[Rechazo]]:
    out, rech = _tipar(df, source_file, "entidad")
    out = out.rename(columns={"descr_tipo_transaccion": "tipo_transaccion",
                              "descr_tipo_entidad": "tipo_entidad", "descr_entidad": "entidad"})  # fmt: skip
    llave = ["anio", "mes", "tipo_transaccion", "tipo_entidad", "entidad"]
    dup = out.duplicated(llave, keep=False)
    if dup.any():
        raise ValueError(
            f"{source_file}: {int(dup.sum())} filas repiten el grano {llave}"
        )
    return out[COLUMNAS_ENTIDAD], rech
