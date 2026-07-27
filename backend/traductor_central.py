"""
Módulo 2.0 - Traductor Central.

S2N: glosas (orden LSCh) + modalidad  ->  español natural.
N2S: español natural                  ->  glosas (orden LSCh).

Sigue siendo heurístico (simulador). Cuando conectes el LLM/intérprete real,
solo cambia el cuerpo de traducir_senas_a_natural / traducir_natural_a_senas.
Se ampliaron los casos para cubrir las 8 oraciones del guion del intérprete falso.
"""
import asyncio
from typing import Dict, Any, List


class TraductorCentral20:
    def __init__(self):
        pass

    async def traducir_senas_a_natural(self, glosas: List[str], intencion: str) -> str:
        if not glosas:
            return ""

        g = [x.lower() for x in glosas]
        await asyncio.sleep(0.015)  # latencia simulada

        # --- Casos alineados con el guion del intérprete falso ---
        if "comer" in g and "manzana" in g:
            return "Yo me estoy comiendo una manzana."
        if "ir" in g and "casa" in g and intencion == "interrogativa":
            return "¿Vas a ir a tu casa?"
        if "silencio" in g and intencion == "imperativa":
            return "¡Por favor, guarda silencio y siéntate!"
        if "gustar" in g and "ver" in g and intencion == "exclamativa":
            return "¡Qué alegría me da verte!"
        if "quizás" in g and "llover" in g:
            return "Tal vez mañana llueva."
        if "ojalá" in g and "aprobar" in g:
            return "Ojalá apruebes el examen."
        if "dar" in g and "agua" in g:
            return "Dame agua, por favor."
        if "nombre" in g and "cuál" in g:
            return "¿Cómo te llamas?"

        # --- Fallback genérico según modalidad ---
        base = " ".join(glosas).capitalize()
        if intencion == "interrogativa":
            return f"¿{base}?"
        if intencion == "imperativa":
            return f"¡{base.upper()}!"
        if intencion == "exclamativa":
            return f"¡{base}!"
        return f"{base}."

    async def traducir_natural_a_senas(self, texto_natural: str) -> Dict[str, Any]:
        if not texto_natural:
            return {"glosas": [], "intencion": "enunciativa"}

        await asyncio.sleep(0.015)

        limpio = texto_natural.lower()
        for s in "?¿!¡.,;:":
            limpio = limpio.replace(s, "")
        palabras = limpio.split()

        stop_words = {"el", "la", "los", "las", "un", "una", "unos", "unas",
                      "de", "a", "para", "en", "me", "mi", "se", "y", "o", "que"}
        glosas = [p.upper() for p in palabras if p not in stop_words]

        intencion = "enunciativa"
        if "?" in texto_natural or "¿" in texto_natural:
            intencion = "interrogativa"
        elif "!" in texto_natural or "¡" in texto_natural:
            intencion = "exclamativa"

        return {"glosas": glosas, "intencion": intencion}

    async def procesar_solicitud_traduccion(self, payload_json: Dict[str, Any]) -> Dict[str, Any]:
        modo = payload_json.get("modo", "S2N")

        if modo == "S2N":
            texto_final = await self.traducir_senas_a_natural(
                payload_json.get("glosas", []),
                payload_json.get("intencion_predominante", "enunciativa"),
            )
            return {"status": "translated", "modo": "S2N", "resultado": texto_final}

        if modo == "N2S":
            res = await self.traducir_natural_a_senas(payload_json.get("texto_natural", ""))
            return {
                "status": "translated",
                "modo": "N2S",
                "glosas_resultado": res["glosas"],
                "intencion_detectada": res["intencion"],
            }

        return {"status": "error", "message": f"Modo '{modo}' no soportado."}
