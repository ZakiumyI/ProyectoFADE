"""
Módulo 2.0 - Traductor Central.

S2N: glosas (orden LSCh) + modalidad -> español natural, vía LLM (Ollama u otro).
N2S: español -> glosas (orden LSCh).

La traducción S2N usa un LLM con un prompt que le da la gramática LSCh, ejemplos
(few-shot) y la modalidad, para que reordene, conjugue y agregue artículos. Si el
LLM no está activo o falla, cae a un fallback que al menos respeta las glosas.

Config por variables de entorno:
    FADE_LLM=1                       activa el LLM
    FADE_LLM_MODELO=llama3.1         nombre EXACTO de 'ollama list'
    FADE_LLM_URL=http://localhost:11434/api/generate
    FADE_LLM_TIMEOUT=120             segundos (la 1ª llamada carga el modelo y tarda)
"""
import os
import json
import asyncio
import urllib.request
from typing import Dict, Any, List

USAR_LLM = os.environ.get("FADE_LLM", "0") == "1"
LLM_URL = os.environ.get("FADE_LLM_URL", "http://localhost:11434/api/generate")
LLM_MODELO = os.environ.get("FADE_LLM_MODELO", "llama3.1")
LLM_TIMEOUT = float(os.environ.get("FADE_LLM_TIMEOUT", "120"))

# Instrucciones + ejemplos few-shot que suben mucho la calidad y consistencia.
INSTRUCCIONES = (
    "Eres un traductor profesional de Lengua de Señas Chilena (LSCh) a español.\n"
    "Recibes una secuencia de GLOSAS (palabras en el orden en que se señan) y la MODALIDAD.\n"
    "La gramática LSCh difiere del español: el orden no es el mismo, no hay artículos ni verbos\n"
    "conjugados, y los marcadores de tiempo suelen ir al inicio. Debes producir UNA sola oración\n"
    "en español natural, bien conjugada y con artículos, respetando la modalidad:\n"
    "- enunciativa: afirmación normal.\n"
    "- interrogativa: pregunta entre ¿ ?.\n"
    "- exclamativa: exclamación entre ¡ !.\n"
    "- imperativa: una orden o petición.\n"
    "- dubitativa: expresa duda (quizás, tal vez).\n"
    "- desiderativa: expresa deseo (ojalá, espero que).\n"
    "Responde SOLO con la oración final: sin comillas, sin explicaciones, sin prefijos."
)

EJEMPLOS = [
    ("yo comer manzana", "enunciativa", "Me estoy comiendo una manzana."),
    ("mañana yo comer manzana", "enunciativa", "Mañana voy a comer una manzana."),
    ("tú ir casa", "interrogativa", "¿Vas a ir a tu casa?"),
    ("ojalá tú ir casa", "desiderativa", "Ojalá vayas a tu casa."),
    ("silencio tú sentar", "imperativa", "¡Guarda silencio y siéntate!"),
    ("quizás mañana llover", "dubitativa", "Quizás mañana llueva."),
    ("gustar ver tú", "exclamativa", "¡Qué alegría verte!"),
]

# Atajos demo (coincidencia EXACTA de toda la secuencia) para no gastar el LLM en la demo base.
FRASES_DEMO = {
    ("yo", "comer", "manzana"): "Yo me estoy comiendo una manzana.",
    ("tú", "ir", "casa"): "¿Vas a ir a tu casa?",
}


def _construir_prompt(glosas: List[str], intencion: str, deletreadas: List[str] = None) -> str:
    ejemplos = "\n".join(f"Glosas: {g}\nModalidad: {m}\nEspañol: {s}" for g, m, s in EJEMPLOS)
    nota_deletreo = ""
    if deletreadas:
        solo_deletreo = all(g in deletreadas for g in glosas)
        nota_deletreo = (
            "\n\nATENCIÓN: estas glosas fueron DELETREADAS letra por letra y pueden venir "
            "pegadas, incompletas o con errores. Interprétalas como la(s) palabra(s) en español "
            "que representan, corrigiéndolas y separándolas si hace falta (ej. 'gatonegro' -> "
            "'gato negro', 'holra' -> 'hola'). NO agregues verbos, artículos ni completes una "
            "oración que no esté; devuelve solo esa(s) palabra(s) ya corregidas. No inventes.\n"
            f"Glosas deletreadas: {', '.join(deletreadas)}"
        )
        if solo_deletreo:
            nota_deletreo += (
                "\nEn este caso TODA la entrada es deletreo: responde únicamente con la palabra "
                "o palabras corregidas (ej. 'gato negro'), sin ninguna frase alrededor."
            )
    return (
        f"{INSTRUCCIONES}\n\nEjemplos:\n{ejemplos}{nota_deletreo}\n\n"
        f"Ahora traduce:\nGlosas: {' '.join(glosas)}\nModalidad: {intencion}\nEspañol:"
    )


def _limpiar(texto: str) -> str:
    import re
    t = (texto or "").strip()
    # Quita una etiqueta inicial (aunque venga seguida de saltos de línea)
    t = re.sub(r'^\s*(español|oración|traducción)\s*:\s*', '', t, flags=re.IGNORECASE)
    for linea in t.splitlines():          # primera línea no vacía
        if linea.strip():
            t = linea.strip()
            break
    return t.strip('"' + "'«»").strip()


class TraductorCentral20:
    def __init__(self):
        pass

    async def traducir_senas_a_natural(self, glosas: List[str], intencion: str,
                                       deletreadas: List[str] = None) -> str:
        if not glosas:
            return ""
        deletreadas = deletreadas or []
        clave = tuple(g.lower() for g in glosas)

        if clave in FRASES_DEMO and not deletreadas:
            return FRASES_DEMO[clave]

        if USAR_LLM:
            texto = await asyncio.to_thread(self._llm_glosas_a_espanol, list(glosas), intencion, list(deletreadas))
            if texto:
                return texto

        # Fallback (sin LLM): respeta las glosas aunque quede rough.
        base = " ".join(glosas).capitalize()
        if intencion == "interrogativa":
            return f"¿{base}?"
        if intencion == "imperativa":
            return f"¡{base.upper()}!"
        if intencion == "exclamativa":
            return f"¡{base}!"
        return f"{base}."

    def _llm_glosas_a_espanol(self, glosas: List[str], intencion: str, deletreadas: List[str] = None) -> str:
        cuerpo = json.dumps({
            "model": LLM_MODELO,
            "prompt": _construir_prompt(glosas, intencion, deletreadas or []),
            "stream": False,
            "keep_alive": "10m",          # mantiene el modelo caliente entre oraciones
            "options": {"temperature": 0.3, "num_predict": 80},
        }).encode()
        req = urllib.request.Request(LLM_URL, data=cuerpo,
                                     headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=LLM_TIMEOUT) as r:
                data = json.loads(r.read())
            salida = _limpiar(data.get("response") or "")
            print(f"[MÓDULO 2.0] LLM ({LLM_MODELO}) {glosas} -> {salida!r}")
            return salida
        except Exception as e:
            print(f"[MÓDULO 2.0] LLM no disponible ({type(e).__name__}: {e}); uso fallback.")
            return ""

    async def traducir_natural_a_senas(self, texto_natural: str) -> Dict[str, Any]:
        if not texto_natural:
            return {"glosas": [], "intencion": "enunciativa"}
        limpio = texto_natural.lower()
        for s in "?¿!¡.,;:":
            limpio = limpio.replace(s, "")
        stop_words = {"el", "la", "los", "las", "un", "una", "unos", "unas",
                      "de", "a", "para", "en", "me", "mi", "se", "y", "o", "que"}
        glosas = [p.upper() for p in limpio.split() if p not in stop_words]
        intencion = "enunciativa"
        if "?" in texto_natural or "¿" in texto_natural:
            intencion = "interrogativa"
        elif "!" in texto_natural or "¡" in texto_natural:
            intencion = "exclamativa"
        return {"glosas": glosas, "intencion": intencion}

    async def procesar_solicitud_traduccion(self, payload_json: Dict[str, Any]) -> Dict[str, Any]:
        modo = payload_json.get("modo", "S2N")
        if modo == "S2N":
            texto = await self.traducir_senas_a_natural(
                payload_json.get("glosas", []),
                payload_json.get("intencion_predominante", "enunciativa"),
                payload_json.get("deletreadas", []),
            )
            return {"status": "translated", "modo": "S2N", "resultado": texto}
        if modo == "N2S":
            res = await self.traducir_natural_a_senas(payload_json.get("texto_natural", ""))
            return {"status": "translated", "modo": "N2S",
                    "glosas_resultado": res["glosas"], "intencion_detectada": res["intencion"]}
        return {"status": "error", "message": f"Modo '{modo}' no soportado."}
