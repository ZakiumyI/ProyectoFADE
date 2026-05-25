from collections import Counter
from typing import Dict, List, Optional, Any

class ConsolidadorOracion:
    def __init__(self):
        # Almacenamiento en memoria volátil para la oración en progreso
        self.stack_conceptos: List[str] = []
        self.historial_intenciones: List[str] = []
        
    def procesar_evento(self, concepto: str, confianza: float, intencion: str) -> Optional[Dict[str, Any]]:
        """
        Recibe las salidas filtradas del Módulo 1.2.
        Acumula datos o gatilla la consolidación final de la oración.
        """
        # CASO A: Se detecta el final de la oración o una pausa larga de cierre
        if concepto in ["FINAL_ORACION", "NADA"] or intencion == "FINAL_ORACION":
            if len(self.stack_conceptos) > 0:
                return self._consolidar_y_limpiar()
            return None

        # CASO B: Recibimos un concepto válido y estabilizado desde el Módulo 1.2
        if confianza > 0.80:
            # Evitamos insertar la misma palabra de forma consecutiva idéntica (doble validación)
            if len(self.stack_conceptos) == 0 or self.stack_conceptos[-1] != concepto:
                self.stack_conceptos.append(concepto)
                self.historial_intenciones.append(intencion)
                
                # Log de desarrollo en la terminal para ver cómo crece el stack
                print(f"\n[MÓDULO 1.3] Agregado: '{concepto}' ({intencion}) | Stack Actual: {self.stack_conceptos}")
                
        return None

    def _consolidar_y_limpiar(self) -> Dict[str, Any]:
        """
        Calcula estadísticas de la oración recopilada, define la intención 
        predominante por mayoría y arma el payload para el Sintetizador.
        """
        # 1. Determinar la intención más probable por votación con fallback seguro
        conteo_intenciones = Counter(self.historial_intenciones)
        
        if conteo_intenciones:
            intencion_predominante, votos = conteo_intenciones.most_common(1)[0]
            confianza_intencion = round(votos / len(self.historial_intenciones), 2)
        else:
            # Fallback en caso de que el historial de intenciones esté vacío
            intencion_predominante = "enunciativa"
            confianza_intencion = 1.0

        # 2. Construir el paquete estructurado de salida (Output del Módulo 1.3)
        payload_consolidado = {
            "status": "ready_to_translate",
            "glosas": list(self.stack_conceptos),
            "intencion_predominante": intencion_predominante,
            "metatada_consolidacion": {
                "total_palabras": len(self.stack_conceptos),
                "confianza_intencion": confianza_intencion,
                "distribucion_votos": dict(conteo_intenciones)
            }
        }

        print(f"\n🚀 [MÓDULO 1.3] ¡Oración cerrada exitosamente!")
        print(f"   -> Glosas: {payload_consolidado['glosas']}")
        print(f"   -> Intención Ganadora: {intencion_predominante} (Confianza: {confianza_intencion})\n")

        # 3. Limpiar el estado de la memoria para la siguiente oración
        self.stack_conceptos.clear()
        self.historial_intenciones.clear()

        return payload_consolidado
        """
        Calcula estadísticas de la oración recopilada, define la intención 
        predominante por mayoría y arma el payload para el Sintetizador.
        """
        # 1. Determinar la intención más probable por votación (Moda estadística)
        conteo_intenciones = Counter(self.historial_intenciones)
        # most_common(1) devuelve una lista con una tupla: [("interrogativa", cantidad)]
        intencion_predominante, votos = conteo_intenciones.most_common(1)[0]
        
        # Calcular el ratio de acuerdo / confianza de la intención
        confianza_intencion = round(votos / len(self.historial_intenciones), 2)

        # 2. Construir el paquete estructurado de salida (Output del Módulo 1.3)
        payload_consolidado = {
            "status": "ready_to_translate",
            "glosas": list(self.stack_conceptos),
            "intencion_predominante": intencion_predominante,
            "metatada_consolidacion": {
                "total_palabras": len(self.stack_conceptos),
                "confianza_intencion": confianza_intencion,
                "distribucion_votos": dict(conteo_intenciones)
            }
        }

        print(f"\n🚀 [MÓDULO 1.3] ¡Oración cerrada exitosamente!")
        print(f"   -> Glosas: {payload_consolidado['glosas']}")
        print(f"   -> Intención Ganadora: {intencion_predominante} (Confianza: {confianza_intencion})\n")

        # 3. Limpiar el estado de la memoria para la siguiente oración
        self.stack_conceptos.clear()
        self.historial_intenciones.clear()

        return payload_consolidado