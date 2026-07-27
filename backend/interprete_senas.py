"""
Módulo 1.2 - Intérprete de Señas.

Contrato que cumple el módulo falso (hoy) y el modelo real (después). La frontera
está dibujada aquí: el resto del sistema depende de esta interfaz.

procesar_ventana(ventana) -> uno de:
    {"tipo": "glosa",  "glosa": str, "confianza": float}   # seña léxica (una palabra)
    {"tipo": "letra",  "letra": str, "confianza": float}   # una letra deletreada (dactilológico)
    {"tipo": "reposo"}                                      # nada / mano en reposo / transición

El DELETREO se emite letra por letra. La SesionCaptura las acumula y las une en una
palabra cuando el deletreo termina (llega una seña léxica o hay una pausa). El modelo
real reconocerá letras con una "cabeza" distinta a la de señas léxicas.

evaluar_modalidad(segmento) -> {"modalidad": str, "confianza": float}   # una vez, al cerrar
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Any
import numpy as np


class InterpreteSenas(ABC):
    @abstractmethod
    def procesar_ventana(self, ventana: np.ndarray) -> Dict[str, Any]:
        ...

    @abstractmethod
    def evaluar_modalidad(self, segmento: np.ndarray) -> Dict[str, Any]:
        ...

    def reiniciar(self) -> None:
        pass

    # Modo deletreo (opción A). El intérprete real los sobrescribe; el falso los ignora.
    def iniciar_deletreo(self) -> None:
        pass

    def terminar_deletreo(self) -> None:
        pass


# Guion del falso. Cada oración es una lista de "tokens":
#   "palabra"            -> seña léxica
#   {"deletreo": "ana"}  -> se deletrea letra por letra
GUION_DEFECTO: List[Dict[str, Any]] = [
    {"tokens": ["yo", "comer", "manzana"],                 "modalidad": "enunciativa"},
    {"tokens": ["tú", "ir", "casa"],                       "modalidad": "interrogativa"},
    {"tokens": ["yo", "nombre", {"deletreo": "ana"}],      "modalidad": "enunciativa"},
    {"tokens": ["silencio", "tú", "sentar"],               "modalidad": "imperativa"},
    {"tokens": ["gustar", "ver", "tú"],                    "modalidad": "exclamativa"},
    {"tokens": ["quizás", "mañana", "llover"],             "modalidad": "dubitativa"},
    {"tokens": ["ojalá", "tú", "aprobar", "examen"],       "modalidad": "desiderativa"},
    {"tokens": [{"deletreo": "pedro"}, "ir", "casa"],      "modalidad": "enunciativa"},
]


class InterpreteFalso(InterpreteSenas):
    """
    Ignora el contenido de los frames. Recorre el guion emitiendo señas léxicas y,
    en los tokens de deletreo, una letra a la vez. Cada paso dura 'ventanas_por_glosa'
    ventanas; al terminar la oración, emite reposo.
    """
    def __init__(self, guion: List[Dict[str, Any]] = None, ventanas_por_glosa: int = 2):
        self.guion = guion or GUION_DEFECTO
        self.ventanas_por_glosa = ventanas_por_glosa
        self.idx_oracion = 0
        self._contador = 0

    def _oracion_actual(self) -> Dict[str, Any]:
        return self.guion[self.idx_oracion % len(self.guion)]

    def _plan(self) -> List[tuple]:
        """Aplana los tokens en una lista de emisiones: ('glosa', x) o ('letra', c)."""
        plan = []
        for tok in self._oracion_actual()["tokens"]:
            if isinstance(tok, dict) and "deletreo" in tok:
                for ch in tok["deletreo"]:
                    plan.append(("letra", ch))
            else:
                plan.append(("glosa", tok))
        return plan

    def procesar_ventana(self, ventana: np.ndarray) -> Dict[str, Any]:
        plan = self._plan()
        paso = self._contador // self.ventanas_por_glosa
        self._contador += 1
        if paso < len(plan):
            tipo, val = plan[paso]
            if tipo == "glosa":
                return {"tipo": "glosa", "glosa": val, "confianza": 0.93}
            return {"tipo": "letra", "letra": val, "confianza": 0.90}
        return {"tipo": "reposo"}

    def evaluar_modalidad(self, segmento: np.ndarray) -> Dict[str, Any]:
        return {"modalidad": self._oracion_actual()["modalidad"], "confianza": 0.90}

    def avanzar_oracion(self) -> None:
        self.idx_oracion += 1
        self._contador = 0

    def reiniciar(self) -> None:
        self._contador = 0
