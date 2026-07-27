"""
Sesión de captura (una por conexión WebSocket).

Flujo con confirmación (perfilado):
  CAPTURANDO ── timeout de reposo ──▶ CONFIRMANDO ── confirmar/corregir ──▶ REPRODUCIENDO
     ▲                                                                          │
     └──────────────────────────  grabar_nuevo  ───────────────────────────────┘

Mientras no está en CAPTURANDO, ignora los frames entrantes.
Al cerrar una oración NO se traduce de inmediato: se guarda como "pendiente" y se
espera a que el usuario confirme (correcta) o corrija (glosas finales distintas).
La traducción y la voz usan las GLOSAS FINALES, no las detectadas.
"""
import time
import numpy as np
from typing import Optional, List, Dict, Any

ESTADO_CAPTURANDO = "CAPTURANDO"
ESTADO_CONFIRMANDO = "CONFIRMANDO"
ESTADO_REPRODUCIENDO = "REPRODUCIENDO"


class SesionCaptura:
    def __init__(self, interprete, consolidador,
                 ventana: int = 20, paso: int = 5, timeout_reposo_seg: float = 2.0):
        self.interprete = interprete
        self.consolidador = consolidador
        self.ventana = ventana
        self.paso = paso
        self.timeout_reposo_seg = timeout_reposo_seg

        self.estado = ESTADO_CAPTURANDO
        self.buffer_frames: List[np.ndarray] = []
        self.segmento_frames: List[np.ndarray] = []
        self._frames_desde_ventana = 0
        self._ts_ultimo_concepto: Optional[float] = None
        self._pendiente: Optional[Dict[str, Any]] = None  # {"payload":..., "frames": np.ndarray}

    def ingerir_frame(self, vector: np.ndarray) -> Optional[Dict[str, Any]]:
        """
        Devuelve un evento para el front, o None:
          - {"tipo": "glosa", "glosa": str, "stack": [...]}   -> concepto capturado
          - {"tipo": "lista", "payload": {...}}               -> oración lista para confirmar
        """
        if self.estado != ESTADO_CAPTURANDO:
            return None

        self.buffer_frames.append(vector)
        self.segmento_frames.append(vector)
        if len(self.buffer_frames) > self.ventana:
            self.buffer_frames.pop(0)
        self._frames_desde_ventana += 1

        if self._frames_desde_ventana >= self.paso and len(self.buffer_frames) >= self.ventana:
            self._frames_desde_ventana = 0
            salida = self.interprete.procesar_ventana(np.stack(self.buffer_frames))

            if not salida["es_reposo"]:
                self._ts_ultimo_concepto = time.monotonic()
                if self.consolidador.agregar_glosa(salida["glosa"], salida["confianza"]):
                    return {"tipo": "glosa", "glosa": salida["glosa"],
                            "stack": list(self.consolidador.stack_conceptos)}
            elif self._ts_ultimo_concepto is not None and self.consolidador.tiene_contenido():
                if time.monotonic() - self._ts_ultimo_concepto >= self.timeout_reposo_seg:
                    return self._cerrar_oracion()

        return None

    def _cerrar_oracion(self) -> Optional[Dict[str, Any]]:
        segmento_np = np.stack(self.segmento_frames) if self.segmento_frames else np.empty((0, 1629))
        modalidad = self.interprete.evaluar_modalidad(segmento_np)  # UNA vez, sobre todo el segmento
        payload = self.consolidador.cerrar_oracion(modalidad["modalidad"], modalidad["confianza"])
        self._limpiar_captura()
        if payload is None:
            self.estado = ESTADO_CAPTURANDO
            return None
        # Guardamos como pendiente de confirmación (frames incluidos, para el feedback)
        self._pendiente = {"payload": payload, "frames": segmento_np}
        self.estado = ESTADO_CONFIRMANDO
        return {"tipo": "lista", "payload": payload}

    def confirmar(self, glosas_finales: Optional[List[str]], modificada: bool) -> Optional[Dict[str, Any]]:
        """
        El usuario confirma (correcta) o corrige (glosas_finales distintas).
        Devuelve lo necesario para traducir + guardar feedback, o None si no hay pendiente.
        """
        if not self._pendiente:
            return None
        payload_det = self._pendiente["payload"]
        frames = self._pendiente["frames"]
        modalidad = payload_det["intencion_predominante"]

        finales = list(glosas_finales) if glosas_finales else list(payload_det["glosas"])

        payload_final = {
            "status": "ready_to_translate",
            "modo": "S2N",
            "glosas": finales,
            "intencion_predominante": modalidad,
            "metadata_consolidacion": {
                "total_palabras": len(finales),
                "confianza_intencion": payload_det["metadata_consolidacion"]["confianza_intencion"],
                "modo_operacion": "Sign_to_Natural",
            },
        }
        resultado = {
            "payload_final": payload_final,
            "frames": frames,
            "glosas_detectadas": list(payload_det["glosas"]),
            "glosas_finales": finales,
            "modificada": bool(modificada),
            "modalidad": modalidad,
        }
        self._pendiente = None
        self.estado = ESTADO_REPRODUCIENDO
        return resultado

    def descartar(self) -> None:
        """El usuario dice que la oración estaba completamente mal: se descarta sin guardar."""
        self._pendiente = None
        self._limpiar_captura()
        self.estado = ESTADO_CAPTURANDO

    def grabar_nuevo(self) -> None:
        self.consolidador.reiniciar()
        if hasattr(self.interprete, "avanzar_oracion"):
            self.interprete.avanzar_oracion()
        self._pendiente = None
        self._limpiar_captura()
        self.estado = ESTADO_CAPTURANDO

    def _limpiar_captura(self) -> None:
        self.buffer_frames.clear()
        self.segmento_frames.clear()
        self._frames_desde_ventana = 0
        self._ts_ultimo_concepto = None
        if hasattr(self.interprete, "reiniciar"):
            self.interprete.reiniciar()
