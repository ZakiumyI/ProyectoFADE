"""
Sesión de captura (una por conexión WebSocket).

Estados: CAPTURANDO -> CONFIRMANDO -> REPRODUCIENDO, con grabar_nuevo para volver.

DELETREO: cuando el intérprete emite letras, se acumulan en un buffer aparte y se
muestran en vivo. La palabra deletreada se "arma" (entra al stack como una glosa)
cuando llega una seña léxica o cuando hay una pausa corta (deletreo_fin_seg).
"""
import time
import numpy as np
from typing import Optional, List, Dict, Any

ESTADO_CAPTURANDO = "CAPTURANDO"
ESTADO_CONFIRMANDO = "CONFIRMANDO"
ESTADO_REPRODUCIENDO = "REPRODUCIENDO"


class SesionCaptura:
    def __init__(self, interprete, consolidador,
                 ventana: int = 20, paso: int = 5,
                 timeout_reposo_seg: float = 2.0, deletreo_fin_seg: float = 0.8):
        self.interprete = interprete
        self.consolidador = consolidador
        self.ventana = ventana
        self.paso = paso
        self.timeout_reposo_seg = timeout_reposo_seg
        self.deletreo_fin_seg = deletreo_fin_seg

        self.estado = ESTADO_CAPTURANDO
        self.buffer_frames: List[np.ndarray] = []
        self.segmento_frames: List[np.ndarray] = []
        self._frames_desde_ventana = 0
        self._ts_ultimo_concepto: Optional[float] = None
        self._letras: List[str] = []
        self._ts_ultima_letra: Optional[float] = None
        self._deletreo_manual = False   # True mientras el usuario deletrea con el botón
        self._pendiente: Optional[Dict[str, Any]] = None

    def ingerir_frame(self, vector: np.ndarray) -> Optional[Dict[str, Any]]:
        """
        Eventos devueltos (o None):
          {"tipo": "glosa", "glosa": str, "stack": [...]}   -> palabra en el stack
          {"tipo": "letra", "letras": [...]}                -> deletreo en progreso
          {"tipo": "lista", "payload": {...}}               -> oración lista para confirmar
        """
        if self.estado != ESTADO_CAPTURANDO:
            return None

        self.buffer_frames.append(vector)
        self.segmento_frames.append(vector)
        if len(self.buffer_frames) > self.ventana:
            self.buffer_frames.pop(0)
        self._frames_desde_ventana += 1

        if not (self._frames_desde_ventana >= self.paso and len(self.buffer_frames) >= self.ventana):
            return None
        self._frames_desde_ventana = 0

        salida = self.interprete.procesar_ventana(np.stack(self.buffer_frames))
        tipo = salida.get("tipo", "reposo")
        ahora = time.monotonic()

        # --- Seña léxica ---
        if tipo == "glosa":
            flush = self._flush_deletreo()  # si había letras, primero se arma la palabra
            self._ts_ultimo_concepto = ahora
            added = self.consolidador.agregar_glosa(salida["glosa"], salida["confianza"])
            if flush or added:
                return {"tipo": "glosa", "glosa": salida["glosa"],
                        "stack": list(self.consolidador.stack_conceptos)}
            return None

        # --- Letra (deletreo) ---
        if tipo == "letra":
            self._ts_ultimo_concepto = ahora
            self._ts_ultima_letra = ahora
            # anti-rebote: el intérprete repite la misma letra varias ventanas
            if not self._letras or self._letras[-1] != salida["letra"]:
                self._letras.append(salida["letra"])
                return {"tipo": "letra", "letras": list(self._letras)}
            return None

        # --- Reposo ---
        # En modo deletreo MANUAL (botón), las pausas entre letras son normales:
        # no se arma la palabra ni se cierra la oración hasta pulsar "Terminar".
        if self._deletreo_manual:
            return None
        # 1) Fin de palabra deletreada (pausa corta): se arma la palabra.
        if self._letras and self._ts_ultima_letra is not None:
            if ahora - self._ts_ultima_letra >= self.deletreo_fin_seg:
                palabra = self._flush_deletreo()
                if palabra:
                    return {"tipo": "glosa", "glosa": palabra,
                            "stack": list(self.consolidador.stack_conceptos)}
        # 2) Cierre de oración (pausa larga).
        if self._ts_ultimo_concepto is not None and self.consolidador.tiene_contenido():
            if ahora - self._ts_ultimo_concepto >= self.timeout_reposo_seg:
                self._flush_deletreo()  # por si algo quedó pendiente
                return self._cerrar_oracion()
        return None

    def _flush_deletreo(self) -> Optional[str]:
        """Une las letras acumuladas en una palabra y la agrega al stack. Devuelve la palabra o None."""
        if not self._letras:
            return None
        palabra = "".join(self._letras)
        self._letras = []
        self._ts_ultima_letra = None
        self.consolidador.agregar_glosa(palabra, 0.9, deletreada=True)
        self._ts_ultimo_concepto = time.monotonic()
        return palabra

    def _cerrar_oracion(self) -> Optional[Dict[str, Any]]:
        segmento_np = np.stack(self.segmento_frames) if self.segmento_frames else np.empty((0, 1629))
        modalidad = self.interprete.evaluar_modalidad(segmento_np)
        payload = self.consolidador.cerrar_oracion(modalidad["modalidad"], modalidad["confianza"])
        self._limpiar_captura()
        if payload is None:
            self.estado = ESTADO_CAPTURANDO
            return None
        self._pendiente = {"payload": payload, "frames": segmento_np}
        self.estado = ESTADO_CONFIRMANDO
        return {"tipo": "lista", "payload": payload}

    def confirmar(self, glosas_finales: Optional[List[str]], modificada: bool) -> Optional[Dict[str, Any]]:
        if not self._pendiente:
            return None
        payload_det = self._pendiente["payload"]
        frames = self._pendiente["frames"]
        modalidad = payload_det["intencion_predominante"]
        finales = list(glosas_finales) if glosas_finales else list(payload_det["glosas"])

        # Marca de deletreo: se conserva para las glosas finales que sigan siendo deletreadas
        set_deletreadas = set(payload_det.get("deletreadas", []))
        deletreadas_finales = [g for g in finales if g in set_deletreadas]

        payload_final = {
            "status": "ready_to_translate", "modo": "S2N", "glosas": finales,
            "deletreadas": deletreadas_finales,
            "intencion_predominante": modalidad,
            "metadata_consolidacion": {
                "total_palabras": len(finales),
                "confianza_intencion": payload_det["metadata_consolidacion"]["confianza_intencion"],
                "modo_operacion": "Sign_to_Natural",
            },
        }
        resultado = {
            "payload_final": payload_final, "frames": frames,
            "glosas_detectadas": list(payload_det["glosas"]),
            "glosas_finales": finales, "modificada": bool(modificada), "modalidad": modalidad,
        }
        self._pendiente = None
        self.estado = ESTADO_REPRODUCIENDO
        return resultado

    def iniciar_deletreo(self) -> None:
        if self.estado == ESTADO_CAPTURANDO and hasattr(self.interprete, "iniciar_deletreo"):
            self.interprete.iniciar_deletreo()
            self._deletreo_manual = True

    def terminar_deletreo(self):
        """Sale del modo deletreo y arma la palabra acumulada. Devuelve evento glosa o None."""
        self._deletreo_manual = False
        if hasattr(self.interprete, "terminar_deletreo"):
            self.interprete.terminar_deletreo()
        if self.estado != ESTADO_CAPTURANDO:
            return None
        palabra = self._flush_deletreo()
        if palabra:
            return {"tipo": "glosa", "glosa": palabra,
                    "stack": list(self.consolidador.stack_conceptos)}
        return None

    def descartar(self) -> None:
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
        self._letras = []
        self._ts_ultima_letra = None
        self._deletreo_manual = False
        if hasattr(self.interprete, "reiniciar"):
            self.interprete.reiniciar()
