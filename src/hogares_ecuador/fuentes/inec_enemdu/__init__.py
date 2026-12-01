"""INEC: ENEMDU anual y de diciembre (perfil: docs/fuentes/inec_enemdu.md; decisiones H2, H3).

- ANUAL: EMPLEO/<AAAA>/anual/2_BDD_DATOS_ABIERTOS_ENEMDU_<AAAA>_CSV.zip (12 submuestras
  mensuales con fexp anual) → data/raw/enemdu_anual/<AAAA>/
- DICIEMBRE: POBREZA/<AAAA>/Diciembre/Bases_de_Datos_ENEMDU_diciembre_<AAAA>.zip (zip con un
  zip CSV dentro; base de pobreza semestral) → data/raw/pobreza/<AAAA>-12/

Se leen desde el zip, sin descomprimir a disco. Ver docs/fuentes para las trampas (ceros a
la izquierda perdidos en la anual, fexp no comparable entre bases, quiebre 2020–2021).
"""

from __future__ import annotations

import io
import json
import logging
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd
import psycopg

from hogares_ecuador.config.settings import RAW_DIR
from hogares_ecuador.fuentes.base import Archivo, Fuente, ResultadoCarga
from hogares_ecuador.nucleo import descarga, dominios, meta, refresco
from hogares_ecuador.nucleo.carga import upsert_via_temp
from hogares_ecuador.nucleo.geografia import Ubicacion, registrar_ubicaciones

log = logging.getLogger(__name__)

WEB = "https://www.ecuadorencifras.gob.ec/documentos/web-inec/"
URL = {
    "ANUAL": WEB + "EMPLEO/{a}/anual/2_BDD_DATOS_ABIERTOS_ENEMDU_{a}_CSV.zip",
    "DICIEMBRE": WEB + "POBREZA/{a}/Diciembre/Bases_de_Datos_ENEMDU_diciembre_{a}.zip",
}
CARPETA = {"ANUAL": RAW_DIR / "enemdu_anual", "DICIEMBRE": RAW_DIR / "pobreza"}
PRIMER_ANIO = 2021
REFRESCO = Path(__file__).with_name("refresco.sql")
COLS_PERSONA = [
    "base", "periodo", "id_persona", "id_hogar", "id_vivienda", "periodo_mes", "codigo_parroquia",
    "area", "estrato", "upm", "sexo", "edad", "nivel_instruccion", "condact", "empleo",
    "desempleo", "secemp", "rama1", "grupo1", "clase_ciiu", "ingreso_laboral_usd",
    "ingreso_laboral_no_informa", "ingreso_per_capita_usd", "pobreza", "pobreza_extrema", "fexp",
    "source_file",
]  # fmt: skip
COLS_HOGAR = ["base", "periodo", "id_hogar", "id_vivienda", "periodo_mes", "codigo_parroquia",
              "area", "fexp", "variables", "source_file"]  # fmt: skip
NO_INFORMA = 999999


def _csvs(ruta: Path) -> dict[str, bytes]:
    """{nombre en minúsculas: bytes} de los CSV del zip, abriendo un zip anidado si lo hay."""
    out = {}
    with zipfile.ZipFile(ruta) as z:
        for n in z.namelist():
            if n.lower().endswith("_csv.zip"):
                with zipfile.ZipFile(io.BytesIO(z.read(n))) as interno:
                    out |= {
                        m.lower(): interno.read(m)
                        for m in interno.namelist()
                        if m.lower().endswith(".csv")
                    }
            elif n.lower().endswith(".csv"):
                out[n.lower()] = z.read(n)
    return out


def _leer(contenido: bytes, nombre: str) -> pd.DataFrame:
    texto = contenido.decode("utf-8-sig")
    if "�" in texto:
        raise ValueError(f"{nombre}: caracteres U+FFFD (codificación dañada)")
    df = pd.read_csv(io.StringIO(texto), sep=";", dtype=str, keep_default_na=False)
    return df.apply(lambda c: c.str.strip())


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.str.replace(",", "."), errors="coerce")


def _int(s: pd.Series) -> pd.Series:
    return _num(s).astype("Int64")


def personas(
    df: pd.DataFrame, base: str, periodo: str, source_file: str
) -> pd.DataFrame:
    faltan = {
        "ciudad",
        "id_persona",
        "id_hogar",
        "fexp",
        "pobreza",
        "condact",
        "p40",
        "ingrl",
        "ingpc",
    } - set(df.columns)
    if faltan:
        raise ValueError(f"{source_file}: faltan columnas {sorted(faltan)}")
    ingrl = _num(df.ingrl)
    out = pd.DataFrame({
        "base": base, "periodo": periodo, "id_persona": df.id_persona, "id_hogar": df.id_hogar,
        "id_vivienda": df.id_vivienda, "periodo_mes": _int(df.periodo),
        "codigo_parroquia": df.ciudad.str.zfill(6), "area": _int(df.area), "estrato": df.estrato,
        "upm": df.upm, "sexo": _int(df.p02), "edad": _int(df.p03), "nivel_instruccion": _int(df.nnivins),
        "condact": _int(df.condact), "empleo": df.empleo == "1", "desempleo": df.desempleo == "1",
        "secemp": _int(df.secemp), "rama1": _int(df.rama1), "grupo1": _int(df.grupo1),
        "clase_ciiu": df.p40.where(df.p40 != "").str.zfill(4),
        "ingreso_laboral_usd": ingrl.where(ingrl != NO_INFORMA),
        "ingreso_laboral_no_informa": ingrl == NO_INFORMA,
        "ingreso_per_capita_usd": _num(df.ingpc), "pobreza": _int(df.pobreza),
        "pobreza_extrema": _int(df.epobreza), "fexp": _num(df.fexp), "source_file": source_file,
    })  # fmt: skip
    if out.fexp.isna().any() or (out.fexp <= 0).any():
        raise ValueError(f"{source_file}: fexp nulo o no positivo")
    if out.id_persona.duplicated().any():
        raise ValueError(f"{source_file}: id_persona repetido")
    return out[COLS_PERSONA]


def hogares(
    df: pd.DataFrame, base: str, periodo: str, source_file: str
) -> pd.DataFrame:
    llaves = {"area", "ciudad", "id_hogar", "id_vivienda", "periodo", "fexp"}
    otras = [c for c in df.columns if c not in llaves]
    out = pd.DataFrame({
        "base": base, "periodo": periodo, "id_hogar": df.id_hogar, "id_vivienda": df.id_vivienda,
        "periodo_mes": _int(df.periodo), "codigo_parroquia": df.ciudad.str.zfill(6),
        "area": _int(df.area), "fexp": _num(df.fexp),
        "variables": [json.dumps(r, ensure_ascii=False) for r in df[otras].to_dict("records")],
        "source_file": source_file,
    })  # fmt: skip
    if out.id_hogar.duplicated().any():
        raise ValueError(f"{source_file}: id_hogar repetido")
    return out[COLS_HOGAR]


class InecEnemdu(Fuente):
    nombre = "inec_enemdu"
    dominio = "hogares"
    descripcion = (
        "INEC ENEMDU anual y de diciembre: microdato de personas y hogares, indicadores"
    )

    def descubrir(self, en_disco: bool = False) -> list[Archivo]:
        out = []
        if en_disco:
            for z in sorted(CARPETA["ANUAL"].glob("????/*.zip")):
                out.append(Archivo("", "ANUAL", date(int(z.parent.name), 12, 31), z))
            for z in sorted(CARPETA["DICIEMBRE"].glob("????-12/*.zip")):
                out.append(
                    Archivo("", "DICIEMBRE", date(int(z.parent.name[:4]), 12, 31), z)
                )
            return out
        for anio in range(PRIMER_ANIO, date.today().year + 1):
            for base, plantilla in URL.items():
                url = plantilla.format(a=anio)
                if descarga.existe(url):
                    carpeta = CARPETA[base] / (
                        str(anio) if base == "ANUAL" else f"{anio}-12"
                    )
                    out.append(
                        Archivo(
                            url,
                            base,
                            date(anio, 12, 31),
                            carpeta / url.rsplit("/", 1)[-1],
                        )
                    )
        return out

    def descargar(self, archivos: list[Archivo]) -> list[Archivo]:
        for a in archivos:
            descarga.bajar(a.url, a.destino)
        return [a for a in archivos if a.destino.exists()]

    def cargar(self, conn: psycopg.Connection, archivos: list[Archivo], corrida_id: int,
               reprocesar: bool = False) -> ResultadoCarga:  # fmt: skip
        res = ResultadoCarga()
        cargado = False
        dominios.registrar(conn, self.nombre, {"NACIONAL", "URBANO", "RURAL"})
        for a in archivos:
            source_file = meta.ruta_relativa(a.destino)
            sha = meta.sha256_archivo(a.destino)
            if not reprocesar and meta.ya_cargado(conn, source_file, sha):
                log.info("%s ya cargado, se omite", source_file)
                continue
            base, anio = a.tipo_reporte, a.fecha_corte.year
            periodo = str(anio) if base == "ANUAL" else f"{anio}12"
            csvs = _csvs(a.destino)
            n_per = next(n for n in csvs if "persona" in n)
            n_viv = next(n for n in csvs if "vivienda" in n)
            per = personas(_leer(csvs[n_per], n_per), base, periodo, source_file)
            hog = hogares(_leer(csvs[n_viv], n_viv), base, periodo, source_file)
            meses = per.periodo_mes.dropna().astype(int)
            quiebre = bool(((meses >= 202009) & (meses <= 202105)).any())
            conn.execute(
                """INSERT INTO hogares.dim_periodo_encuesta (encuesta, base, periodo, fecha_id,
                       version_fexp, flag_quiebre, source_file)
                   VALUES ('ENEMDU', %s, %s, %s, %s, %s, %s)
                   ON CONFLICT (encuesta, base, periodo) DO UPDATE SET version_fexp = EXCLUDED.version_fexp,
                       flag_quiebre = EXCLUDED.flag_quiebre, source_file = EXCLUDED.source_file""",
                (
                    base,
                    periodo,
                    anio * 10000 + 1231,
                    a.destino.name,
                    quiebre,
                    source_file,
                ),
            )
            n, sin = registrar_ubicaciones(conn, self.nombre, (
                Ubicacion("PARROQUIA", c) for c in set(per.codigo_parroquia) | set(hog.codigo_parroquia)))  # fmt: skip
            if sin:
                res.avisos.append(
                    f"{base} {periodo}: {sin} de {n} parroquias sin equivalente en la DPA"
                )
            upsert_via_temp(conn, "staging_hogares", "enemdu_hogar", COLS_HOGAR, ["base", "periodo", "id_hogar"],
                            COLS_HOGAR[3:], hog.itertuples(index=False, name=None))  # fmt: skip
            _, cambiadas = upsert_via_temp(conn, "staging_hogares", "enemdu_persona", COLS_PERSONA,
                                           ["base", "periodo", "id_persona"], COLS_PERSONA[3:],
                                           per.itertuples(index=False, name=None))  # fmt: skip
            meta.registrar_archivo(
                conn,
                source_file,
                sha,
                self.nombre,
                base,
                a.fecha_corte,
                len(per),
                corrida_id,
            )
            log.info("%s %s: %d personas, %d hogares, población expandida %.0f", base, periodo, len(per),
                     len(hog), per.fexp.sum())  # fmt: skip
            res.filas += len(per) + len(hog)
            res.cambiadas += cambiadas
            cargado = True
        if cargado or reprocesar:
            refresco.ejecutar(conn, REFRESCO)
        return res
