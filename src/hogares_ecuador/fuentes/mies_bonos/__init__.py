"""MIES/MTDH: bonos y pensiones (perfil: docs/fuentes/mies_bonos.md).

Un CSV mensual de beneficiarios anónimos (~277 MB), publicado en paquetes CKAN trimestrales
cuyo prefijo cambia con el nombre del ministerio (MIES_, MDH_, MTDH_). Se descubren por la
API, filtrando recursos `*_BONOS_PENSIONES_<AAAA>_<MES>_CSV`. El mes del archivo es el
periodo. Se carga agregado por todas las columnas (decisión H5: sin monto).

Por volumen, `PRIMER_ANIO` limita qué meses se descubren para descarga.
"""

from __future__ import annotations

import logging
import re
from datetime import date
from pathlib import Path

import pandas as pd
import psycopg

from hogares_ecuador.config.settings import RAW_DIR
from hogares_ecuador.fuentes.base import Archivo, Fuente, Rechazo, ResultadoCarga
from hogares_ecuador.nucleo import ckan, descarga, meta, refresco
from hogares_ecuador.nucleo.carga import upsert_via_temp
from hogares_ecuador.nucleo.geografia import (
    Ubicacion,
    normalizar_codigo,
    registrar_ubicaciones,
)

log = logging.getLogger(__name__)

ORGANIZACION = "ministerio-de-inclusion-economica-y-social"
PRIMER_ANIO = 2026
MESES = {m: i for i, m in enumerate(
    ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO",
     "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"], start=1)}  # fmt: skip
RECURSO = re.compile(r"BONOS_PENSIONES_(\d{4})_([A-Z]+)_CSV", re.I)
ENCABEZADO = ["zonas_plani", "distritomies", "idprov17", "PROVINCIA", "idcant17", "CANTON",
              "idparr17", "PARROQUIA", "AREA_VIE", "TIPOBENEFICIO", "edad",
              "SEXO_BENEFICIARIO", "TIPO_DISCA_CONA", "porcentaje", "etnia"]  # fmt: skip
COLUMNAS = ["anio", "mes", "zona_planificacion", "distrito_mies", "codigo_canton",
            "codigo_parroquia", "parroquia_nombre", "area", "tipo_beneficio", "edad", "sexo",
            "tipo_discapacidad", "porcentaje_discapacidad", "etnia", "beneficiarios_n",
            "source_file"]  # fmt: skip
LLAVE = COLUMNAS[:4] + COLUMNAS[5:6] + COLUMNAS[7:14]
CARPETA = RAW_DIR / "mies"
REFRESCO = Path(__file__).with_name("refresco.sql")


def _fin_de_mes(anio: int, mes: int) -> date:
    return (pd.Timestamp(anio, mes, 1) + pd.offsets.MonthEnd(0)).date()


def agregar(df: pd.DataFrame, anio: int, mes: int, source_file: str) -> pd.DataFrame:
    if list(df.columns) != ENCABEZADO:
        raise ValueError(f"{source_file}: encabezado inesperado {list(df.columns)}")
    d = df.apply(lambda c: c.str.strip())
    d = d.rename(columns={
        "zonas_plani": "zona_planificacion", "distritomies": "distrito_mies",
        "PARROQUIA": "parroquia_nombre", "AREA_VIE": "area", "TIPOBENEFICIO": "tipo_beneficio",
        "SEXO_BENEFICIARIO": "sexo", "TIPO_DISCA_CONA": "tipo_discapacidad",
        "porcentaje": "porcentaje_discapacidad"})  # fmt: skip
    d["codigo_canton"] = d.idcant17.map(lambda c: normalizar_codigo(c, "CANTON"))
    d["codigo_parroquia"] = d.idparr17.map(lambda c: normalizar_codigo(c, "PARROQUIA"))
    grupo = [
        c
        for c in COLUMNAS
        if c not in ("anio", "mes", "beneficiarios_n", "source_file")
    ]
    out = (
        d.groupby(grupo, as_index=False, dropna=False)
        .size()
        .rename(columns={"size": "beneficiarios_n"})
    )
    out["anio"], out["mes"], out["source_file"] = anio, mes, source_file
    dup = out.duplicated(LLAVE, keep=False)
    if dup.any():  # un código de parroquia con dos nombres o dos cantones
        raise ValueError(
            f"{source_file}: {int(dup.sum())} grupos repiten la llave {LLAVE}"
        )
    return out[COLUMNAS]


class MiesBonos(Fuente):
    nombre = "mies_bonos"
    dominio = "hogares"
    descripcion = "MIES/MTDH beneficiarios de bonos y pensiones por parroquia (mensual)"

    def descubrir(self, en_disco: bool = False) -> list[Archivo]:
        if en_disco:
            out = []
            for r in sorted(CARPETA.glob("????-??/*bonos_pensiones_*_csv.csv")):
                anio, mes = map(int, r.parent.name.split("-"))
                out.append(Archivo("", "bonos", _fin_de_mes(anio, mes), r))
            return out
        out = []
        for pkg in ckan.paquetes("bonos pensiones", ORGANIZACION):
            for res in pkg["resources"]:
                m = RECURSO.search(res.get("name") or "")
                if not m or (res.get("format") or "").upper() != "CSV":
                    continue
                anio, mes = int(m.group(1)), MESES.get(m.group(2).upper())
                if not mes or anio < PRIMER_ANIO:
                    continue
                nombre = res["url"].rsplit("/", 1)[-1].lower()
                out.append(Archivo(res["url"], "bonos", _fin_de_mes(anio, mes),
                                   CARPETA / f"{anio}-{mes:02d}" / nombre))  # fmt: skip
        return sorted({a.destino: a for a in out}.values(), key=lambda a: a.fecha_corte)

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
            df = pd.read_csv(
                a.destino,
                sep=";",
                dtype=str,
                encoding="utf-8-sig",
                keep_default_na=False,
            )
            if df.apply(lambda c: c.str.contains("�", regex=False)).any().any():
                raise ValueError(
                    f"{source_file}: caracteres U+FFFD (codificación dañada)"
                )
            agg = agregar(df, a.fecha_corte.year, a.fecha_corte.month, source_file)
            log.info(
                "%s: %d beneficiarios → %d grupos", a.destino.name, len(df), len(agg)
            )
            ubic = agg[
                ["codigo_parroquia", "parroquia_nombre", "codigo_canton"]
            ].drop_duplicates()
            n, sin = registrar_ubicaciones(conn, self.nombre, (
                Ubicacion("PARROQUIA", c, nom, cc) for c, nom, cc in ubic.itertuples(index=False)))  # fmt: skip
            if sin:
                res.avisos.append(
                    f"{a.destino.name}: {sin} de {n} parroquias sin equivalente en la DPA"
                )
            sin_edad = int((df.edad.str.strip() == "").sum())
            if sin_edad:
                res.avisos.append(
                    f"{a.destino.name}: {sin_edad} beneficiarios sin edad publicada"
                )
            _, cambiadas = upsert_via_temp(conn, "staging_hogares", "transferencia_mes", COLUMNAS,
                                           LLAVE, ["codigo_canton", "beneficiarios_n", "source_file"],
                                           agg.itertuples(index=False, name=None))  # fmt: skip
            meta.registrar_archivo(conn, source_file, sha, self.nombre, a.tipo_reporte,
                                   a.fecha_corte, len(df), corrida_id)  # fmt: skip
            res.filas += len(agg)
            res.cambiadas += cambiadas
            cargado = True
        if cargado or reprocesar:
            refresco.ejecutar(conn, REFRESCO)
        return res


__all__ = ["MiesBonos", "Rechazo"]
