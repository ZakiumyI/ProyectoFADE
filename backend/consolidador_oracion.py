"""
Módulo 1.3 - Consolidador de Oración.

Acumula las glosas confiables (con anti-rebote de repeticiones consecutivas) y
marca cuáles vinieron de DELETREO, para que el traductor las interprete distinto.
La modalidad la entrega el servidor una vez, al cerrar.
"""
from typing import Dict, List, Optional, Any


class ConsolidadorOracion:
    def __init__(self, umbral_confianza: float = 0.80):
        self.stack_conceptos: List[str] = []
        self.deletreadas: List[bool] = []   # paralelo a stack_conceptos
        self.umbral_confianza = umbral_confianza

    def agregar_glosa(self, glosa: str, confianza: float, deletreada: bool = False) -> bool:
        """Agrega una glosa. 'deletreada' marca que vino de deletreo (letra por letra)."""
        if confianza < self.umbral_confianza:
            return False
        # Anti-rebote: ignora la repetición consecutiva del mismo concepto.
        if not self.stack_conceptos or self.stack_conceptos[-1] != glosa:
            self.stack_conceptos.append(glosa)
            self.deletreadas.append(deletreada)
            print(f"[MÓDULO 1.3] Agregado: '{glosa}'{' (deletreo)' if deletreada else ''} | Stack: {self.stack_conceptos}")
            return True
        return False

    def tiene_contenido(self) -> bool:
        return len(self.stack_conceptos) > 0

    def cerrar_oracion(self, modalidad: str, confianza_modalidad: float) -> Optional[Dict[str, Any]]:
        if not self.stack_conceptos:
            return None

        # lista de glosas (strings) que fueron deletreadas
        deletreadas = [g for g, f in zip(self.stack_conceptos, self.deletreadas) if f]
        payload = {
            "status": "ready_to_translate",
            "modo": "S2N",
            "glosas": list(self.stack_conceptos),
            "deletreadas": deletreadas,
            "intencion_predominante": modalidad,
            "metadata_consolidacion": {
                "total_palabras": len(self.stack_conceptos),
                "confianza_intencion": round(confianza_modalidad, 2),
                "modo_operacion": "Sign_to_Natural",
            },
        }
        print(f"🚀 [MÓDULO 1.3] Oración cerrada: {self.stack_conceptos} | deletreadas={deletreadas} | modalidad={modalidad}")
        self.reiniciar()
        return payload

    def reiniciar(self) -> None:
        self.stack_conceptos.clear()
        self.deletreadas.clear()
