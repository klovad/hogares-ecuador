"""Contrato común de una fuente (decisión G5).

Cada fuente vive en su propio paquete (`fuentes/<nombre>/`) y expone una subclase de
`Fuente`. El orquestador (orquestacion.py) solo conoce este contrato:

    descubrir()  -> qué archivos hay publicados (URL, tipo de reporte, fecha de corte)
    descargar()  -> los baja a data/raw/<fuente>/... si no están ya en disco
    cargar()     -> parsea, resuelve llaves, sube a staging y refresca el esquema hogares,
                    dentro de la transacción que abre el orquestador

Las llaves se resuelven en Python ANTES de staging, como en benchmark-bancos: un nombre de
cantón que no resuelve es un rechazo visible (staging_hogares.rechazo), no un NULL
silencioso en el esquema hogares.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import psycopg


@dataclass(frozen=True)
class Archivo:
    """Un archivo publicado por la fuente."""

    url: str
    tipo_reporte: str  # archivo lógico dentro de la fuente, p. ej. "establecimiento"
    fecha_corte: date  # a qué fecha corresponden los datos
    destino: Path  # ruta absoluta en data/raw/


@dataclass
class Rechazo:
    source_file: str
    fila_num: int
    motivo: str
    detalle: str
    fila: dict
    tipo_reporte: str = ""


@dataclass
class ResultadoCarga:
    filas: int = 0
    cambiadas: int = 0
    rechazos: list[Rechazo] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


class Fuente(ABC):
    nombre: str  # clave de registro y de meta_hogares.source_files.fuente
    dominio: str  # "hogares" (ref es de empresas-ecuador: aquí solo se lee)
    descripcion: str

    @abstractmethod
    def descubrir(self, en_disco: bool = False) -> list[Archivo]:
        """Publicados en la fuente o, con en_disco, los ya descargados del último corte."""

    @abstractmethod
    def descargar(self, archivos: list[Archivo]) -> list[Archivo]:
        """Devuelve los archivos que quedaron en disco."""

    @abstractmethod
    def cargar(
        self,
        conn: psycopg.Connection,
        archivos: list[Archivo],
        corrida_id: int,
        reprocesar: bool = False,
    ) -> ResultadoCarga: ...
