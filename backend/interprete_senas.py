"""
Módulo 1.2 - Intérprete de Señas.

Define el CONTRATO que cumplirá tanto el módulo falso (hoy) como el modelo de IA
real (después). La frontera está dibujada aquí: el resto del sistema depende de
esta interfaz, no de la implementación. El día de mañana, si el modelo real vive
en un servicio GPU aparte, basta con escribir un cliente delgado que herede de
InterpreteSenas y nadie más en el código se entera.

CONTRATO:
  - procesar_ventana(ventana): se llama continuamente mientras el usuario captura.
      Recibe una ventana de frames (T, 1629) y devuelve la glosa de ESA ventana.
  - evaluar_modalidad(segmento): se llama UNA sola vez, al cerrar la oración.
      Recibe TODOS los frames del segmento y devuelve la modalidad de la oración
      completa (aquí es donde vivirá la cabeza de cara del modelo real).
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Any
import numpy as np


class InterpreteSenas(ABC):
    @abstractmethod
    def procesar_ventana(self, ventana: np.ndarray) -> Dict[str, Any]:
        """ventana: np.ndarray (T, 1629) -> {'glosa', 'confianza', 'es_reposo'}"""
        ...

    @abstractmethod
    def evaluar_modalidad(self, segmento: np.ndarray) -> Dict[str, Any]:
        """segmento: np.ndarray (T_total, 1629) -> {'modalidad', 'confianza'}"""
        ...

    def reiniciar(self) -> None:
        """Reset de estado interno. Opcional (el falso lo usa para el guion)."""
        pass


# --------------------------------------------------------------------------- #
# Guion del intérprete falso: 8 oraciones que cubren las 6 modalidades RAE.
# El campo 'glosas' es lo que "reconocería" el modelo; 'modalidad' es lo que
# devolvería la cabeza de cara al cerrar la oración.
# --------------------------------------------------------------------------- #
GUION_DEFECTO: List[Dict[str, Any]] = [
    {"glosas": ["yo", "comer", "manzana"],           "modalidad": "enunciativa"},
    {"glosas": ["tú", "ir", "casa"],                 "modalidad": "interrogativa"},
    {"glosas": ["silencio", "tú", "sentar"],         "modalidad": "imperativa"},
    {"glosas": ["gustar", "ver", "tú"],              "modalidad": "exclamativa"},
    {"glosas": ["quizás", "mañana", "llover"],       "modalidad": "dubitativa"},
    {"glosas": ["ojalá", "tú", "aprobar", "examen"], "modalidad": "desiderativa"},
    {"glosas": ["dar", "tú", "agua"],                "modalidad": "imperativa"},
    {"glosas": ["nombre", "tú", "cuál"],             "modalidad": "interrogativa"},
]


class InterpreteFalso(InterpreteSenas):
    """
    Ignora por completo el contenido de los frames: solo cuenta cuántas ventanas
    han pasado para ir "emitiendo" las glosas de la oración actual del guion, y
    luego reposo. Así ejercita el mecanismo real (ventaneo + reposo + cierre por
    timeout) sin necesidad de un modelo entrenado.
    """
    def __init__(self, guion: List[Dict[str, Any]] = None, ventanas_por_glosa: int = 2):
        self.guion = guion or GUION_DEFECTO
        self.ventanas_por_glosa = ventanas_por_glosa
        self.idx_oracion = 0
        self._contador_ventanas = 0

    def _oracion_actual(self) -> Dict[str, Any]:
        return self.guion[self.idx_oracion % len(self.guion)]

    def procesar_ventana(self, ventana: np.ndarray) -> Dict[str, Any]:
        glosas = self._oracion_actual()["glosas"]
        paso = self._contador_ventanas // self.ventanas_por_glosa
        self._contador_ventanas += 1

        if paso < len(glosas):
            return {"glosa": glosas[paso], "confianza": 0.93, "es_reposo": False}
        # Ya emitió toda la oración: de aquí en adelante, reposo (dispara el timeout).
        return {"glosa": "REPOSO", "confianza": 1.0, "es_reposo": True}

    def evaluar_modalidad(self, segmento: np.ndarray) -> Dict[str, Any]:
        # El modelo real miraría 'segmento' (foco en cara). El falso devuelve el guion.
        return {"modalidad": self._oracion_actual()["modalidad"], "confianza": 0.90}

    def avanzar_oracion(self) -> None:
        """Pasa a la siguiente oración del guion (lo llama el botón 'grabar nuevo')."""
        self.idx_oracion += 1
        self._contador_ventanas = 0

    def reiniciar(self) -> None:
        self._contador_ventanas = 0
