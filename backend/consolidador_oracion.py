"""
Módulo 1.3 - Consolidador de Oración.

Reescrito: ya NO vota la intención. La modalidad es una propiedad de la oración
completa y se la entrega el servidor una sola vez al cerrar (viene de
interprete.evaluar_modalidad sobre todo el segmento). Aquí solo se acumulan las
glosas confiables, con anti-rebote de repeticiones consecutivas.
"""
from typing import Dict, List, Optional, Any


class ConsolidadorOracion:
    def __init__(self, umbral_confianza: float = 0.80):
        self.stack_conceptos: List[str] = []
        self.umbral_confianza = umbral_confianza

    def agregar_glosa(self, glosa: str, confianza: float) -> bool:
        """Devuelve True si la glosa se agregó al stack (para el streaming en vivo)."""
        if confianza < self.umbral_confianza:
            return False
        # Anti-rebote: ignora la repetición consecutiva del mismo concepto.
        # NOTA: en LSCh la reduplicación puede ser gramatical (plural/énfasis);
        # cuando exista el modelo real conviene revisar si querés conservarla.
        if not self.stack_conceptos or self.stack_conceptos[-1] != glosa:
            self.stack_conceptos.append(glosa)
            print(f"[MÓDULO 1.3] Agregado: '{glosa}' | Stack: {self.stack_conceptos}")
            return True
        return False

    def tiene_contenido(self) -> bool:
        return len(self.stack_conceptos) > 0

    def cerrar_oracion(self, modalidad: str, confianza_modalidad: float) -> Optional[Dict[str, Any]]:
        if not self.stack_conceptos:
            return None

        payload = {
            "status": "ready_to_translate",
            "modo": "S2N",
            "glosas": list(self.stack_conceptos),
            "intencion_predominante": modalidad,   # nombre conservado para el Módulo 2.0
            "metadata_consolidacion": {
                "total_palabras": len(self.stack_conceptos),
                "confianza_intencion": round(confianza_modalidad, 2),
                "modo_operacion": "Sign_to_Natural",
            },
        }
        print(f"🚀 [MÓDULO 1.3] Oración cerrada: {self.stack_conceptos} | modalidad={modalidad}")
        self.reiniciar()
        return payload

    def reiniciar(self) -> None:
        self.stack_conceptos.clear()
