"""Unidad del Registro Social: cubo de hogares por parroquia (perfil:
docs/fuentes/registro_social.md).

Paquete CKAN `urs_hogares_<AAAA>`: CSV `hogares_rs18.csv` y diccionario (`*_dd_*.xlsx`) con
la fecha de corte ("Base Registro Social con corte al DD de <mes> de AAAA") y el catálogo
de categorías, que se carga en hogares.dim_categoria. Los archivos quedan en
data/raw/registro_social/<AAAA-MM>/ (mes del corte).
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
from hogares_ecuador.nucleo import ckan, descarga, meta, refresco
from hogares_ecuador.nucleo.carga import upsert_via_temp
from hogares_ecuador.nucleo.geografia import Ubicacion, registrar_ubicaciones

log = logging.getLogger(__name__)

CARPETA = RAW_DIR / "registro_social"
REFRESCO = Path(__file__).with_name("refresco.sql")
CATEGORICAS = ["s1_id03", "s3_vi02", "s3_vi05_est", "s3_vi04_est", "s3_vi03_est", "s3_vi05",
               "s3_vi04", "s3_vi03", "s3_vi01", "s4_ho08", "s4_ho17", "s4_ho16", "s4_ho06",
               "s4_ho01", "s4_ho19", "s4_ho12", "s4_ho21", "s4_ho22", "decil", "tipo_pob_irs25"]  # fmt: skip
ENCABEZADO = ["s1_id06_cod", "s1_id06_des", "s1_id05_cod", "s1_id05_des", "s1_id04_cod",
              "s1_id04_des", *CATEGORICAS[:18], "decil", "tipo_pob_irs25", "tot_hogares",
              "tot_nucleos", "tot_personas"]  # fmt: skip
COLUMNAS = ["fecha_corte", "codigo_parroquia", "parroquia_nombre", "codigo_canton",
            *CATEGORICAS, "hogares_n", "nucleos_n", "personas_n", "source_file"]  # fmt: skip
LLAVE = ["fecha_corte", "codigo_parroquia", *CATEGORICAS]
MESES = {m: i for i, m in enumerate(
    ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
     "septiembre", "octubre", "noviembre", "diciembre"], start=1)}  # fmt: skip


def fecha_corte(diccionario: Path) -> date:
    d = pd.read_excel(diccionario, sheet_name=0, header=None, dtype=str)
    texto = " ".join(
        str(x) for x in d.iloc[:12, :3].values.ravel() if isinstance(x, str)
    )
    m = re.search(r"corte al (\d{1,2}) de ([a-záéíóú]+) de (\d{4})", texto, re.I)
    if not m:
        raise ValueError(f"{diccionario.name}: no se encontró la fecha de corte")
    return date(int(m.group(3)), MESES[m.group(2).lower()], int(m.group(1)))


def catalogo(diccionario: Path) -> list[tuple[str, str, str, str]]:
    c = pd.read_excel(diccionario, sheet_name=1, header=None, dtype=str)
    i = next(k for k in range(len(c)) if str(c.iat[k, 1]).strip() == "Código")
    c = c.iloc[i + 1 :, 1:5]
    c.columns = ["variable", "descripcion_var", "codigo", "descripcion"]
    c["variable"] = c.variable.ffill()
    c = c.dropna(subset=["codigo", "descripcion"])
    return [("registro_social", v.strip(), str(k).strip(), d.strip())
            for v, k, d in c[["variable", "codigo", "descripcion"]].itertuples(index=False)]  # fmt: skip


class RegistroSocial(Fuente):
    nombre = "registro_social"
    dominio = "hogares"
    descripcion = "Registro Social: cubo de hogares por parroquia (URS)"

    def descubrir(self, en_disco: bool = False) -> list[Archivo]:
        if en_disco:
            out = []
            for d in sorted(CARPETA.glob("????-??")):
                csv, dd = (
                    d / "hogares_rs18.csv",
                    next(d.glob("urs_hogares_dd_*.xlsx"), None),
                )
                if csv.exists() and dd:
                    fc = fecha_corte(dd)
                    out += [
                        Archivo("", "diccionario", fc, dd),
                        Archivo("", "hogares", fc, csv),
                    ]
            return out[-2:]
        pkgs = [p for p in ckan.paquetes("urs hogares", "unidad-del-registro-social")
                if re.fullmatch(r"urs_hogares_\d{4}", p["name"])]  # fmt: skip
        if not pkgs:
            raise ValueError("CKAN: no se encontró el paquete urs_hogares_<AAAA>")
        pkg = max(pkgs, key=lambda p: p["name"])
        dd = next(r for r in pkg["resources"] if "_dd_" in r["url"])
        csv = next(r for r in pkg["resources"] if r["url"].endswith(".csv"))
        tmp = CARPETA / "_descubrir" / dd["url"].rsplit("/", 1)[-1]
        descarga.bajar(dd["url"], tmp)
        fc = fecha_corte(tmp)
        carpeta = CARPETA / f"{fc:%Y-%m}"
        return [Archivo(dd["url"], "diccionario", fc, carpeta / tmp.name),
                Archivo(csv["url"], "hogares", fc, carpeta / "hogares_rs18.csv")]  # fmt: skip

    def descargar(self, archivos: list[Archivo]) -> list[Archivo]:
        for a in archivos:
            tmp = CARPETA / "_descubrir" / a.destino.name
            if (
                a.tipo_reporte == "diccionario"
                and tmp.exists()
                and not a.destino.exists()
            ):
                a.destino.parent.mkdir(parents=True, exist_ok=True)
                tmp.replace(a.destino)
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
            if a.tipo_reporte == "diccionario":
                filas = catalogo(a.destino)
                upsert_via_temp(conn, "hogares", "dim_categoria",
                                ["fuente", "variable", "codigo", "descripcion"],
                                ["fuente", "variable", "codigo"], ["descripcion"], filas,
                                actualiza_fecha=False)  # fmt: skip
                n = len(filas)
            else:
                df = pd.read_csv(a.destino, dtype=str, keep_default_na=False)
                if list(df.columns) != ENCABEZADO:
                    raise ValueError(
                        f"{source_file}: encabezado inesperado {list(df.columns)}"
                    )
                df = df.apply(lambda c: c.str.strip())
                out = df.rename(columns={"s1_id06_cod": "codigo_parroquia", "s1_id06_des": "parroquia_nombre",
                                         "s1_id05_cod": "codigo_canton", "tot_hogares": "hogares_n",
                                         "tot_nucleos": "nucleos_n", "tot_personas": "personas_n"})  # fmt: skip
                out["codigo_parroquia"] = out.codigo_parroquia.str.zfill(6)
                out["codigo_canton"] = out.codigo_canton.str.zfill(4)
                out["fecha_corte"], out["source_file"] = a.fecha_corte, source_file
                for c in ("hogares_n", "nucleos_n", "personas_n"):
                    out[c] = pd.to_numeric(out[c]).astype(int)
                if out.duplicated(LLAVE).any():
                    raise ValueError(f"{source_file}: el cubo repite celdas")
                ubic = out[
                    ["codigo_parroquia", "parroquia_nombre", "codigo_canton"]
                ].drop_duplicates()
                n_u, sin = registrar_ubicaciones(conn, self.nombre, (
                    Ubicacion("PARROQUIA", c, nom, cc) for c, nom, cc in ubic.itertuples(index=False)))  # fmt: skip
                if sin:
                    res.avisos.append(
                        f"{sin} de {n_u} parroquias sin equivalente en la DPA"
                    )
                _, cambiadas = upsert_via_temp(conn, "staging_hogares", "registro_social_hogar", COLUMNAS,
                                               LLAVE, ["parroquia_nombre", "codigo_canton", "hogares_n",
                                                       "nucleos_n", "personas_n", "source_file"],
                                               out[COLUMNAS].itertuples(index=False, name=None))  # fmt: skip
                res.cambiadas += cambiadas
                n = len(out)
                log.info(
                    "%s: %d celdas, %d hogares", a.destino.name, n, out.hogares_n.sum()
                )
            meta.registrar_archivo(conn, source_file, sha, self.nombre, a.tipo_reporte,
                                   a.fecha_corte, n, corrida_id)  # fmt: skip
            res.filas += n
            cargado = True
        if cargado or reprocesar:
            refresco.ejecutar(conn, REFRESCO)
        return res
