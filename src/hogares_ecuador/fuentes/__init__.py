"""Registro de fuentes. Agregar una fuente = crear `fuentes/<nombre>/` con una subclase
de `Fuente` y registrarla aquí. El orden de FUENTES es el orden de `actualizar`.

Las fuentes planificadas, con su prioridad, están en docs/fuentes_datos.md.
"""

from hogares_ecuador.fuentes.base import Archivo, Fuente
from hogares_ecuador.fuentes.bce_iem_salarios import BceIemSalarios
from hogares_ecuador.fuentes.bce_remesas import BceRemesas
from hogares_ecuador.fuentes.inec_canasta import InecCanasta
from hogares_ecuador.fuentes.inec_censo import InecCenso
from hogares_ecuador.fuentes.inec_enemdu import InecEnemdu
from hogares_ecuador.fuentes.inec_ipc import InecIpc
from hogares_ecuador.fuentes.inec_proyecciones import InecProyecciones
from hogares_ecuador.fuentes.mies_bonos import MiesBonos
from hogares_ecuador.fuentes.registro_social import RegistroSocial

FUENTES: dict[str, type[Fuente]] = {
    f.nombre: f
    for f in (
        InecProyecciones,
        BceRemesas,
        MiesBonos,
        RegistroSocial,
        BceIemSalarios,
        InecCanasta,
        InecIpc,
        InecEnemdu,
        InecCenso,
    )
}

__all__ = ["Archivo", "Fuente", "FUENTES"]
