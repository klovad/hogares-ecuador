"""INEC: Índice de Precios al Consumidor, base julio 2025 – junio 2026 = 100 (perfil:
docs/fuentes/inec_ipc.md; decisión H4 / G13).

Archivos (descubiertos en /indice-de-precios-al-consumidor-<AAAA>/):
- de la base (una vez): estructura de la canasta (ponderaciones), clasificación de
  productos (marcas), factores de empalme y series empalmadas → data/raw/ipc/base_jul25-jun26/
- mensual: Tabulados_y_series_historicas_CSV.zip → data/raw/ipc/<AAAA-MM>/. Solo hace falta
  el último: trae toda la historia del índice general y los meses de la base vigente.

Incidencias y coeficientes de empalme se escriben directo en sus hechos (no tienen
staging propio): son tablas pequeñas que se reemplazan completas en cada carga.
"""

from __future__ import annotations

import logging
import re
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd
import psycopg
from nucleo_ecuador.carga import upsert_via_temp
from nucleo_ecuador.fuente import Archivo, Fuente, ResultadoCarga

from hogares_ecuador.config.settings import RAW_DIR
from hogares_ecuador.fuentes.inec_ipc import parser as p
from hogares_ecuador.nucleo import descarga, dominios, meta, refresco

log = logging.getLogger(__name__)

PAGINA = "https://www.ecuadorencifras.gob.ec/indice-de-precios-al-consumidor-{anio}/"
BASE_IPC = "jul2025-jun2026=100"
VERSION = "CCIF2018"
CARPETA_BASE = RAW_DIR / "ipc" / "base_jul25-jun26"
CARPETA = RAW_DIR / "ipc"
REFRESCO = Path(__file__).with_name("refresco.sql")
ORDEN = ["estructura", "clasificacion", "empalme", "empalmadas", "tabulados"]
PATRONES_BASE = {
    "estructura": re.compile(
        r'href="([^"]*Estructura_canasta_IPC_base_jul25-jun26\.xlsx)"'
    ),
    "clasificacion": re.compile(
        r'href="([^"]*Clasificacion_productos_IPC_base_jul25-jun26\.xlsx)"'
    ),
    "empalme": re.compile(
        r'href="([^"]*Inflacion/2026/julio/Factores_de_empalme_IPC\.zip)"'
    ),
    "empalmadas": re.compile(
        r'href="([^"]*Inflacion/2026/julio/Series_empalmadas\.zip)"'
    ),
}
TABULADOS = re.compile(
    r'href="([^"]*Inflacion/(\d{4})/([a-zA-Z]+)/Tabulados_y_series_historicas_CSV\.zip)"'
)
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]  # fmt: skip


class InecIpc(Fuente):
    nombre = "inec_ipc"
    dominio = "hogares"
    descripcion = "INEC IPC base jul 2025 – jun 2026: ponderaciones e índices por producto y ciudad"

    def descubrir(self, en_disco: bool = False) -> list[Archivo]:
        fc_base = date(2026, 6, 30)
        if en_disco:
            out = []
            nombres = {"estructura": "Estructura_canasta*.xlsx", "clasificacion": "Clasificacion_productos*.xlsx",
                       "empalme": "Factores_de_empalme_IPC.zip", "empalmadas": "Series_empalmadas.zip"}  # fmt: skip
            for t, patron in nombres.items():
                r = next(iter(sorted(CARPETA_BASE.glob(patron))), None)
                if r:
                    out.append(Archivo("", t, fc_base, r))
            meses = sorted(
                d
                for d in CARPETA.glob("????-??")
                if (d / "Tabulados_y_series_historicas_CSV.zip").exists()
            )
            if meses:
                a, m = map(int, meses[-1].name.split("-"))
                out.append(Archivo("", "tabulados", (pd.Timestamp(a, m, 1) + pd.offsets.MonthEnd(0)).date(),
                                   meses[-1] / "Tabulados_y_series_historicas_CSV.zip"))  # fmt: skip
            return out
        html = descarga.leer_texto(PAGINA.format(anio=date.today().year))
        out = []
        for t, patron in PATRONES_BASE.items():
            m = patron.search(html)
            if not m:
                raise ValueError(f"No se encontró el archivo de la base: {t}")
            out.append(
                Archivo(
                    m.group(1), t, fc_base, CARPETA_BASE / m.group(1).rsplit("/", 1)[-1]
                )
            )
        tab = [(int(a), MESES.index(mes.lower()) + 1, url) for url, a, mes in TABULADOS.findall(html)
               if mes.lower() in MESES]  # fmt: skip
        a, m, url = max(tab)
        out.append(Archivo(url, "tabulados", (pd.Timestamp(a, m, 1) + pd.offsets.MonthEnd(0)).date(),
                           CARPETA / f"{a}-{m:02d}" / "Tabulados_y_series_historicas_CSV.zip"))  # fmt: skip
        return out

    def descargar(self, archivos: list[Archivo]) -> list[Archivo]:
        for a in archivos:
            descarga.bajar(a.url, a.destino)
        return [a for a in archivos if a.destino.exists()]

    def _ids(self, conn: psycopg.Connection) -> tuple[dict, dict]:
        ccif = dict(
            conn.execute(
                "SELECT codigo, ccif_id FROM hogares.dim_ccif WHERE version_ccif = %s",
                (VERSION,),
            ).fetchall()
        )
        dom = dict(
            conn.execute(
                "SELECT codigo, dominio_id FROM hogares.dim_dominio_estadistico WHERE fuente = %s",
                (self.nombre,),
            ).fetchall()
        )
        return ccif, dom

    def cargar(self, conn: psycopg.Connection, archivos: list[Archivo], corrida_id: int,
               reprocesar: bool = False) -> ResultadoCarga:  # fmt: skip
        res = ResultadoCarga()
        cargado = False
        for a in sorted(archivos, key=lambda x: ORDEN.index(x.tipo_reporte)):
            source_file = meta.ruta_relativa(a.destino)
            sha = meta.sha256_archivo(a.destino)
            if not reprocesar and meta.ya_cargado(conn, source_file, sha):
                log.info("%s ya cargado, se omite", source_file)
                continue
            n = getattr(self, f"_cargar_{a.tipo_reporte}")(
                conn, a.destino, source_file, res
            )
            meta.registrar_archivo(conn, source_file, sha, self.nombre, a.tipo_reporte,
                                   a.fecha_corte, n, corrida_id)  # fmt: skip
            log.info("%s (%s): %d filas", source_file, a.tipo_reporte, n)
            res.filas += n
            cargado = True
        if cargado or reprocesar:
            refresco.ejecutar(conn, REFRESCO)
        return res

    def _cargar_estructura(self, conn, ruta, source_file, res) -> int:
        arbol, pond = p.estructura(pd.read_excel(ruta, header=None, dtype=str))
        upsert_via_temp(conn, "hogares", "dim_ccif",
                        ["version_ccif", "codigo", "nivel", "codigo_padre", "descripcion"],
                        ["version_ccif", "codigo"], ["nivel", "codigo_padre", "descripcion"],
                        ((VERSION, *r) for r in arbol[["codigo", "nivel", "codigo_padre", "descripcion"]]
                         .itertuples(index=False, name=None)), actualiza_fecha=False)  # fmt: skip
        dominios.registrar(conn, self.nombre, set(pond.dominio))
        cols = [
            "base_ipc",
            "dominio",
            "codigo_ccif",
            "nivel",
            "descripcion",
            "ponderacion",
            "source_file",
        ]
        _, cambiadas = upsert_via_temp(
            conn, "staging_hogares", "ipc_ponderacion", cols,
            ["base_ipc", "dominio", "codigo_ccif"], cols[3:],
            ((BASE_IPC, r.dominio, r.codigo, r.nivel, r.descripcion, r.ponderacion, source_file)
             for r in pond.itertuples(index=False)))  # fmt: skip
        res.cambiadas += cambiadas
        return len(pond)

    def _cargar_clasificacion(self, conn, ruta, source_file, res) -> int:
        c = p.clasificacion(pd.read_excel(ruta, header=None, dtype=str))
        with conn.cursor() as cur:
            cur.executemany(
                """UPDATE hogares.dim_ccif SET alimento = %s, iva = %s, bien_servicio = %s, combustible = %s
                   WHERE version_ccif = %s AND codigo = %s""",
                [(r.alimento, r.iva, r.bien_servicio, r.combustible, VERSION, r.codigo)
                 for r in c.itertuples(index=False)],
            )  # fmt: skip
        sin = set(c.codigo) - set(self._ids(conn)[0])
        if sin:
            raise ValueError(
                f"Clasificación: productos que no están en la estructura: {sorted(sin)[:10]}"
            )
        return len(c)

    def _cargar_empalme(self, conn, ruta, source_file, res) -> int:
        with zipfile.ZipFile(ruta) as z:
            nombre = next(n for n in z.namelist() if n.lower().endswith(".xlsx"))
            df = pd.read_excel(z.open(nombre), sheet_name=0, header=None, dtype=str)
        e = p.empalme(df)
        dominios.registrar(conn, self.nombre, set(e.dominio))
        ccif, dom = self._ids(conn)
        sin = set(e.codigo_2018) - set(ccif)
        if sin:
            raise ValueError(
                f"Empalme: códigos CCIF 2018 que no están en la estructura: {sorted(sin)}"
            )
        upsert_via_temp(conn, "hogares", "puente_ccif_1999_2018", ["codigo_1999", "codigo_2018"],
                        ["codigo_1999", "codigo_2018"], [],
                        e[["codigo_1999", "codigo_2018"]].drop_duplicates().itertuples(index=False, name=None),
                        actualiza_fecha=False)  # fmt: skip
        _, cambiadas = upsert_via_temp(
            conn, "hogares", "fact_ipc_empalme",
            ["codigo_1999", "ccif_id", "dominio_id", "coeficiente", "source_file"],
            ["codigo_1999", "ccif_id", "dominio_id"], ["coeficiente", "source_file"],
            ((r.codigo_1999, ccif[r.codigo_2018], dom[r.dominio], r.coeficiente, source_file)
             for r in e.itertuples(index=False)), actualiza_fecha=False)  # fmt: skip
        res.cambiadas += cambiadas
        return len(e)

    def _cargar_indices(self, conn, df: pd.DataFrame, res) -> int:
        dominios.registrar(conn, self.nombre, set(df.dominio))
        _, cambiadas = upsert_via_temp(
            conn, "staging_hogares", "ipc_indice", p.COLUMNAS_INDICE,
            ["serie", "anio", "mes", "dominio", "codigo_ccif"],
            ["nivel", "descripcion", "indice", "source_file"],
            df.itertuples(index=False, name=None))  # fmt: skip
        res.cambiadas += cambiadas
        return len(df)

    def _cargar_empalmadas(self, conn, ruta, source_file, res) -> int:
        with zipfile.ZipFile(ruta) as z:
            partes = [p.indices_ccif(texto, "EMPALMADA", p.dominio_de_ruta(n), source_file)
                      for n, texto in p.zips_anidados(z) if n.endswith("1.Índice.csv")]  # fmt: skip
        return self._cargar_indices(conn, pd.concat(partes, ignore_index=True), res)

    def _cargar_tabulados(self, conn, ruta, source_file, res) -> int:
        partes, inc = [], None
        with zipfile.ZipFile(ruta) as z:
            for n, texto in p.zips_anidados(z):
                if "DECON_01" in n and n.endswith("1.Índice.csv"):
                    partes.append(p.general_historica(texto, source_file))
                elif "DECON_02" in n and n.endswith("1.Índice.csv"):
                    partes.append(
                        p.indices_ccif(
                            texto, "MENSUAL", p.dominio_de_ruta(n), source_file
                        )
                    )
                elif "DECON_03" in n and n.endswith("1.Inc_mens.csv"):
                    inc = p.incidencias(texto, source_file)
        n = self._cargar_indices(conn, pd.concat(partes, ignore_index=True), res)
        if inc is not None:
            ccif, _ = self._ids(conn)
            inc["fecha_id"] = [int((pd.Timestamp(a, m, 1) + pd.offsets.MonthEnd(0)).strftime("%Y%m%d"))
                               for a, m in zip(inc.anio, inc.mes)]  # fmt: skip
            upsert_via_temp(conn, "hogares", "fact_ipc_incidencia_mes",
                            ["fecha_id", "ccif_id", "incidencia_pct", "source_file"],
                            ["fecha_id", "ccif_id"], ["incidencia_pct", "source_file"],
                            ((r.fecha_id, ccif[r.codigo_ccif], r.incidencia_pct, source_file)
                             for r in inc.itertuples(index=False)), actualiza_fecha=False)  # fmt: skip
        return n
