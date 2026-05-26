from collections import Counter
from typing import Dict, List, Optional, Any

class ConsolidadorOracion:
    def __init__(self, modo_defecto: str = "S2N"):
        # Almacenamiento en memoria volátil para la oración en progreso
        self.stack_conceptos: List[str] = []
        self.historial_intenciones: List[str] = []
        self.modo_actual: str = modo_defecto # "S2N" (Señas a Texto) o "N2S" (Texto a Señas)
        
    def establecer_modo(self, nuevo_modo: str):
        """Permite cambiar el modo de traducción desde el main.py dinámicamente"""
        if nuevo_modo in ["S2N", "N2S"]:
            self.modo_actual = nuevo_modo
            # Si cambiamos de modo, limpiamos el stack por seguridad
            self.stack_conceptos.clear()
            self.historial_intenciones.clear()

    def procesar_evento(self, concepto: str, confianza: float, intencion: str, modo: str = "S2N") -> Optional[Dict[str, Any]]:
        """
        Recibe las salidas filtradas del Módulo 1.2.
        """
        # Actualizar el modo si el frontend lo envía explícitamente en la trama
        if modo != self.modo_actual:
            self.establecer_modo(modo)

        # SI ESTAMOS EN MODO TEXTO A SEÑAS, EL CONSOLIDADOR DE COORDENADAS NO DEBE TRABAJAR
        if self.modo_actual == "N2S":
            return None

        # CASO A: Se detecta el final de la oración
        if concepto in ["FINAL_ORACION", "NADA"] or intencion == "FINAL_ORACION":
            if len(self.stack_conceptos) > 0:
                return self._consolidar_y_limpiar()
            return None

        # CASO B: Recibimos un concepto válido
        if confianza > 0.80:
            if len(self.stack_conceptos) == 0 or self.stack_conceptos[-1] != concepto:
                self.stack_conceptos.append(concepto)
                self.historial_intenciones.append(intencion)
                print(f"\n[MÓDULO 1.3] [{self.modo_actual}] Agregado: '{concepto}' | Stack: {self.stack_conceptos}")
                
        return None

    def _consolidar_y_limpiar(self) -> Dict[str, Any]:
        conteo_intenciones = Counter(self.historial_intenciones)
        
        if conteo_intenciones:
            intencion_predominante, votos = conteo_intenciones.most_common(1)[0]
            confianza_intencion = round(votos / len(self.historial_intenciones), 2)
        else:
            intencion_predominante = "enunciativa"
            confianza_intencion = 1.0

        payload_consolidado = {
            "status": "ready_to_translate",
            "modo": self.modo_actual, # Especificamos el modo en la salida
            "glosas": list(self.stack_conceptos),
            "intencion_predominante": intencion_predominante,
            "metatada_consolidacion": {
                "total_palabras": len(self.stack_conceptos),
                "confianza_intencion": confianza_intencion,
                "modo_operacion": "Sign_to_Natural" if self.modo_actual == "S2N" else "Natural_to_Sign",
                "distribucion_votos": dict(conteo_intenciones)
            }
        }

        print(f"\n🚀 [MÓDULO 1.3] ¡Oración cerrada en modo {self.modo_actual}!")
        
        self.stack_conceptos.clear()
        self.historial_intenciones.clear()

        return payload_consolidado