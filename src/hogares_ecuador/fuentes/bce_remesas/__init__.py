"""BCE: remesas de trabajadores por parroquia y por entidad (perfil:
docs/fuentes/bce_remesas.md).

Dos CSV de URL fija que se reemplazan cada trimestre con la serie completa. La fecha de
corte es el `Last-Modified` del servidor y la carpeta de destino lleva esa fecha:
data/raw/remesas/<AAAA-MM-DD>/.
"""

from __future__ import annotations

import email.utils
import logging
from datetime import date
from pathlib import Path

import psycopg

from hogares_ecuador.config.settings import RAW_DIR
from hogares_ecuador.fuentes.base import Archivo, Fuente, ResultadoCarga
from hogares_ecuador.fuentes.bce_remesas import parser as p
from hogares_ecuador.nucleo import descarga, meta, refresco
from hogares_ecuador.nucleo.carga import upsert_via_temp
from hogares_ecuador.nucleo.geografia import Ubicacion, registrar_ubicaciones
from hogares_ecuador.nucleo.red import con_reintentos

log = logging.getLogger(__name__)

BASE = "https://contenido.bce.fin.ec/documentos/Estadisticas/SectorExterno/BalanzaPagos/Remesas/"
ARCHIVOS = {
    "ubicacion": "BDD_Remesas_de_trabajadores.csv",
    "entidad": "BDD_Remesas_de_trabajadores_entidad.csv",
}
CARPETA = RAW_DIR / "remesas"
REFRESCO = Path(__file__).with_name("refresco.sql")


def _last_modified(url: str) -> date:
    import urllib.request

    req = urllib.request.Request(url, method="HEAD", headers=descarga.UA)
    with con_reintentos(
        lambda: urllib.request.urlopen(req, timeout=60), f"HEAD {url}"
    ) as r:
        return email.utils.parsedate_to_datetime(r.headers["Last-Modified"]).date()


class BceRemesas(Fuente):
    nombre = "bce_remesas"
    dominio = "hogares"
    descripcion = "BCE remesas de trabajadores por parroquia y entidad (mensual)"

    def descubrir(self, en_disco: bool = False) -> list[Archivo]:
        if en_disco:
            cortes = sorted(d for d in CARPETA.glob("????-??-??") if d.is_dir())
            if not cortes:
                return []
            d = cortes[-1]
            return [Archivo(BASE + n, t, date.fromisoformat(d.name), d / n)
                    for t, n in ARCHIVOS.items() if (d / n).exists()]  # fmt: skip
        out = []
        for tipo, nombre in ARCHIVOS.items():
            fc = _last_modified(BASE + nombre)
            out.append(
                Archivo(BASE + nombre, tipo, fc, CARPETA / fc.isoformat() / nombre)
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
        for a in archivos:
            source_file = meta.ruta_relativa(a.destino)
            sha = meta.sha256_archivo(a.destino)
            if not reprocesar and meta.ya_cargado(conn, source_file, sha):
                log.info("%s ya cargado, se omite", source_file)
                continue
            if a.tipo_reporte == "ubicacion":
                df = p.leer(a.destino, p.ENCABEZADO_UBICACION)
                filas, rech = p.parsear_ubicacion(df, source_file)
                ubic = filas[
                    ["codigo_parroquia", "parroquia_nombre", "codigo_canton"]
                ].drop_duplicates()
                n, sin = registrar_ubicaciones(conn, self.nombre, (
                    Ubicacion("PARROQUIA", c, nom, cc) for c, nom, cc in ubic.itertuples(index=False)))  # fmt: skip
                if sin:
                    res.avisos.append(
                        f"{sin} de {n} parroquias sin equivalente en la DPA (conservan el cantón)"
                    )
                tabla, cols = "remesas_ubicacion", p.COLUMNAS_UBICACION
                llave = [
                    "anio",
                    "mes",
                    "tipo_transaccion",
                    "tipo_entidad",
                    "codigo_pais",
                    "codigo_parroquia",
                    "sector",
                ]
            else:
                df = p.leer(a.destino, p.ENCABEZADO_ENTIDAD)
                filas, rech = p.parsear_entidad(df, source_file)
                tabla, cols = "remesas_entidad", p.COLUMNAS_ENTIDAD
                llave = ["anio", "mes", "tipo_transaccion", "tipo_entidad", "entidad"]
            _, cambiadas = upsert_via_temp(conn, "staging_hogares", tabla, cols, llave,
                                           [c for c in cols if c not in llave],
                                           filas.itertuples(index=False, name=None))  # fmt: skip
            meta.registrar_archivo(conn, source_file, sha, self.nombre, a.tipo_reporte,
                                   a.fecha_corte, len(df), corrida_id)  # fmt: skip
            res.filas += len(filas)
            res.cambiadas += cambiadas
            res.rechazos.extend(rech)
            cargado = True
        if cargado or reprocesar:
            refresco.ejecutar(conn, REFRESCO)
        return res
