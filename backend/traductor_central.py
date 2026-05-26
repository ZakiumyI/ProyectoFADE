import asyncio
from typing import Dict, Any, List

class TraductorCentral20:
    def __init__(self):
        # Aquí se inicializarían los clientes de API o modelos locales (ej. Ollama, OpenAI o Transformers)
        pass

    async def traducir_senas_a_natural(self, glosas: List[str], intencion: str) -> str:
        """
        Ruta S2N: Toma una lista de glosas y la intención predominante,
        y usa IA (o reglas de mapeo en este prototipo) para sintetizar una oración fluida.
        """
        if not glosas:
            return ""

        # Normalizamos a minúsculas para evaluar las reglas del simulador de forma segura
        glosas_min = [g.lower() for g in glosas]
        
        # Simulamos la latencia de red/cómputo mínima de la IA (15ms) de forma asíncrona
        await asyncio.sleep(0.015)
        
        # =====================================================================
        # ESTRATEGIA DE TRADUCCIÓN HEURÍSTICA (Mapeo de patrones del simulador)
        # =====================================================================
        
        # CASO 1: Opción de prueba - Interrogativa ["tú", "ir", "casa"]
        if "ir" in glosas_min and "casa" in glosas_min and intencion == "interrogativa":
            return "¿Vas a ir a tu casa?"

        # CASO 2: Opción de prueba - Imperativa ["silencio", "tú", "asentar"]
        elif "silencio" in glosas_min and intencion == "imperativa":
            return "¡Por favor, guarda silencio y siéntate!"

        # CASO 3: Opción de prueba - Exclamativa / Sorpresa ["gustar", "ver", "tú"]
        elif "gustar" in glosas_min and "ver" in glosas_min and intencion == "exclamativa":
            return "¡Qué alegría me da verte!"

        # CASO 4: Opción de prueba - Enunciativa ["yo", "comer", "manzana"]
        elif "comer" in glosas_min and "manzana" in glosas_min:
            return "Yo me estoy comiendo una manzana."

        # =====================================================================
        # FALLBACK: Lógica genérica de respaldo si entran combinaciones libres
        # =====================================================================
        texto_base = " ".join(glosas).capitalize()
        
        if intencion == "interrogativa":
            return f"¿{texto_base}?"
        elif intencion == "imperativa":
            return f"¡{texto_base.upper()}!"
        elif intencion == "exclamativa":
            return f"¡{texto_base}!"
        else:
            return f"{texto_base}."

    async def traducir_natural_a_senas(self, texto_natural: str) -> Dict[str, Any]:
        """
        Ruta N2S: Toma un texto fluido en español, extrae su intención
        y lo desglosa en un arreglo de glosas (conceptos) para el avatar 3D.
        """
        if not texto_natural:
            return {"glosas": [], "intencion": "enunciativa"}

        # Simulamos la latencia del modelo de procesamiento de lenguaje natural (NLP)
        await asyncio.sleep(0.015)

        # --- AQUÍ TU IA FILTRARÁ STOPWORDS Y REORDENARÁ LA SINTAXIS (SOV) ---
        texto_limpio = texto_natural.lower().replace("?", "").replace("¿", "").replace("!", "").replace("¡", "")
        palabras = texto_limpio.split()
        
        # Filtro rápido de ruido gramatical (artículos/preposiciones) para la muestra
        stop_words = {"el", "la", "los", "las", "un", "una", "de", "a", "para", "en", "me", "mi"}
        glosas_extraidas = [p.upper() for p in palabras if p not in stop_words]

        # Detección básica de intención por puntuación para el prototipo
        intencion = "enunciativa"
        if "?" in texto_natural or "¿" in texto_natural:
            intencion = "interrogativa"
        elif "!" in texto_natural or "¡" in texto_natural:
            intencion = "imperativa"

        return {
            "glosas": glosas_extraidas,
            "intencion": intencion
        }

    async def procesar_solicitud_traduccion(self, payload_json: Dict[str, Any]) -> Dict[str, Any]:
        """
        Función principal de enrutamiento optimizada. Lee el JSON de entrada,
        detecta el modo (S2N o N2S) y ejecuta la función correspondiente.
        """
        modo = payload_json.get("modo", "S2N")
        
        if modo == "S2N":
            glosas = payload_json.get("glosas", [])
            intencion = payload_json.get("intencion_predominante", "enunciativa")
            
            # Ejecutamos la traducción asíncrona
            texto_final = await self.traducir_senas_a_natural(glosas, intencion)
            
            return {
                "status": "translated",
                "modo": "S2N",
                "resultado": texto_final
            }
            
        elif modo == "N2S":
            texto_origen = payload_json.get("texto_natural", "")
            
            # Ejecutamos la descomposición asíncrona
            resultado_senas = await self.traducir_natural_a_senas(texto_origen)
            
            return {
                "status": "translated",
                "modo": "N2S",
                "glosas_resultado": resultado_senas["glosas"],
                "intencion_detectada": resultado_senas["intencion"]
            }
            
        else:
            return {"status": "error", "message": f"Modo '{modo}' no soportado."}