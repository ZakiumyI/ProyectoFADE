"""
Intérprete real (Módulo 1.2) — versión de ensamblaje.

Hoy usa SOLO la cabeza de deletreo ya entrenada. El reconocedor de palabras
(CNN-1D) todavía no existe, así que fuera del modo deletreo emite 'reposo'.

Modo deletreo (opción A): se activa/desactiva por control explícito (botón en la
app). Mientras está activo, clasifica la mano presente en cada ventana.

FILTRO DE ESTABILIDAD TEMPORAL: para no confundir transiciones con letras, no se
emite una letra apenas el modelo la predice una vez. Se guardan las últimas N
predicciones y solo se emite cuando una misma letra (con confianza suficiente)
es MAYORÍA estable en esa ventana. Además, no se repite una letra ya emitida
hasta que la mano "suelte" (aparezca un hueco). Así:
  - las transiciones (fugaces, cambiantes) se descartan solas,
  - una letra sostenida se emite una sola vez, no en ráfaga.

Requiere: torch y modelos/modelo_deletreo.pt (de entrenar_deletreo.py).
"""
from collections import deque, Counter
import numpy as np
from interprete_senas import InterpreteSenas
from preprocesador_mano import procesar_mano
from modelo_deletreo import ClasificadorDeletreo


class InterpreteReal(InterpreteSenas):
    def __init__(self, ruta_deletreo: str = "modelos/modelo_deletreo.pt",
                 umbral_confianza: float = 0.75,
                 ventana_estab: int = 6, min_repeticiones: int = 4):
        """
        umbral_confianza : confianza mínima por predicción para que "cuente".
        ventana_estab    : cuántas predicciones recientes se miran.
        min_repeticiones : cuántas de esas deben coincidir para emitir la letra.
        """
        self.clf = ClasificadorDeletreo(ruta_deletreo)
        self.umbral = umbral_confianza
        self.ventana_estab = ventana_estab
        self.min_rep = min_repeticiones
        self.modo_deletreo = False
        self._hist = deque(maxlen=ventana_estab)   # predicciones recientes (o None)
        self._ultima_emitida = None                # para no repetir en ráfaga

    def iniciar_deletreo(self) -> None:
        self.modo_deletreo = True
        self._hist.clear()
        self._ultima_emitida = None

    def terminar_deletreo(self) -> None:
        self.modo_deletreo = False
        self._hist.clear()
        self._ultima_emitida = None

    def reiniciar(self) -> None:
        self._hist.clear()
        self._ultima_emitida = None

    def _mano_presente(self, frame: np.ndarray):
        rh, lh = frame[63:126], frame[0:63]   # layout: LH[0:63], RH[63:126]
        if np.any(rh != 0.0):
            return rh.reshape(21, 3)
        if np.any(lh != 0.0):
            return lh.reshape(21, 3)
        return None

    def procesar_ventana(self, ventana: np.ndarray):
        if not self.modo_deletreo:
            return {"tipo": "reposo"}

        mano = self._mano_presente(np.asarray(ventana)[-1])
        if mano is None:
            # Hueco: la mano se soltó -> se permite volver a emitir la misma letra
            self._hist.append(None)
            self._ultima_emitida = None
            return {"tipo": "reposo"}

        r = self.clf.clasificar(procesar_mano(mano))
        pred = r["letra"].lower() if r["confianza"] >= self.umbral else None
        self._hist.append(pred)

        # ¿Hay una letra estable (mayoría) en las últimas ventanas?
        votos = Counter(p for p in self._hist if p is not None)
        if not votos:
            return {"tipo": "reposo"}
        letra, n = votos.most_common(1)[0]
        if n >= self.min_rep and letra != self._ultima_emitida:
            self._ultima_emitida = letra
            return {"tipo": "letra", "letra": letra, "confianza": r["confianza"]}

        return {"tipo": "reposo"}

    def evaluar_modalidad(self, segmento: np.ndarray):
        return {"modalidad": "enunciativa", "confianza": 0.5}
