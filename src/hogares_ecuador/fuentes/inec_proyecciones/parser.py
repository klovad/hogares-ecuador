"""Parser de la hoja 3.4 de Tabulados_Estimacion_Proyeccion_v2.xlsx (perfil:
docs/fuentes/inec_proyecciones.md).

Encabezado en 4 filas: tipo (Estimaciones/Proyecciones), año, área y sexo, con celdas
combinadas que se rellenan hacia la derecha. Las llaves están en las columnas 1–5. Se
descartan las filas Total, la fila Total Nacional, las notas y la columna de sexo Total.
"""

from __future__ import annotations

import pandas as pd

HOJA = "3.4"
ENCABEZADO = ["Código Provincia", "Provincia", "Código Cantón", "Cantón", "Edad"]
COLUMNAS = ["revision", "codigo_canton", "canton_nombre", "anio", "area", "sexo", "edad",
            "tipo_cifra", "poblacion_n", "source_file"]  # fmt: skip


def _fila_encabezado(df: pd.DataFrame) -> int:
    for i in range(min(len(df), 40)):
        if [str(x).strip() for x in df.iloc[i, 1:6]] == ENCABEZADO:
            return i
    raise ValueError(f"Hoja {HOJA}: no se encontró el encabezado {ENCABEZADO}")


def edad_simple(edad: str) -> int:
    return 100 if edad.startswith("100") else int(edad)


def parsear(df: pd.DataFrame, revision: str, source_file: str) -> pd.DataFrame:
    h = _fila_encabezado(df)
    tipo = df.iloc[h, 6:].ffill()
    anio = df.iloc[h + 1, 6:].ffill()
    area = df.iloc[h + 2, 6:].ffill()
    sexo = df.iloc[h + 3, 6:]
    cols = pd.DataFrame({"tipo": tipo, "anio": anio, "area": area, "sexo": sexo})
    cols = cols[cols.sexo.isin(["Hombre", "Mujer"])]
    datos = df.iloc[h + 4 :, :]
    datos = datos[datos[3].notna() & datos[5].notna()]
    datos = datos[datos[5].astype(str).str.strip() != "Total"]
    largo = datos.melt(id_vars=[3, 4, 5], value_vars=list(cols.index), var_name="col",
                       value_name="poblacion_n")  # fmt: skip
    largo = largo.join(cols, on="col")
    out = pd.DataFrame({
        "revision": revision,
        "codigo_canton": largo[3].astype(str).str.strip().str.zfill(4),
        "canton_nombre": largo[4].astype(str).str.strip(),
        "anio": largo.anio.astype(float).astype(int),
        "area": largo.area.astype(str).str.strip(),
        "sexo": largo.sexo.astype(str).str.strip(),
        "edad": largo[5].astype(str).str.strip(),
        "tipo_cifra": largo.tipo.astype(str).str.strip().str.upper().map(
            {"ESTIMACIONES": "ESTIMACION", "PROYECCIONES": "PROYECCION"}),
        "poblacion_n": pd.to_numeric(largo.poblacion_n).round().astype(int),
        "source_file": source_file,
    })  # fmt: skip
    if out.tipo_cifra.isna().any():
        raise ValueError(f"Hoja {HOJA}: tipo de cifra no reconocido en el encabezado")
    return out[COLUMNAS]
