import json
import os
import numpy as np
from typing import Dict, Any, Optional, Tuple

class ProcesadorTramas11:
    def __init__(self):
        self.archivo_guardado = False

    def procesar_json_crudo(self, texto_crudo: str) -> Tuple[Optional[np.ndarray], float]:
        """
        Módulo 1.1: Lee el texto del WebSocket, extrae el vector y lo transforma a NumPy.
        Retorna una tupla (vector_np, timestamp). Si el vector es inválido, retorna (None, 0.0).
        """
        try:
            paquete = json.loads(texto_crudo)
            timestamp = paquete.get("timestamp", 0.0)
            landmarks_crudos = paquete.get("data", [])
            
            vector_np = np.array(landmarks_crudos, dtype=np.float32)
            
            # Validar dimensiones estructurales (1629 floats)
            if vector_np.shape[0] == 1629:
                # Ejecutar guardado de muestra si no se ha hecho en esta sesión
                if not self.archivo_guardado:
                    self._guardar_muestra_inspeccion(timestamp, landmarks_crudos)
                return vector_np, timestamp
                
            print(f"\n[ALERTA MÓDULO 1.1] Dimensión inesperada: {vector_np.shape[0]}")
            return None, 0.0
            
        except Exception as e:
            print(f"\n[ERROR MÓDULO 1.1] Error al parsear trama: {e}")
            return None, 0.0

    def _guardar_muestra_inspeccion(self, timestamp: float, datos_lista: list):
        """Guarda un único frame en disco para revisar el formato del payload."""
        try:
            estructura_muestra = {
                "timestamp": timestamp,
                "total_floats": len(datos_lista),
                "valores": [float(n) for n in datos_lista]
            }
            with open("muestra_formato.json", "w") as f:
                json.dump(estructura_muestra, f, indent=4)
                
            print(f"\n[INFO MÓDULO 1.1] ¡Archivo 'muestra_formato.json' generado ({len(datos_lista)} floats)!")
            self.archivo_guardado = True
        except Exception as e:
            print(f"\n[ERROR MÓDULO 1.1] No se pudo guardar la muestra: {e}")