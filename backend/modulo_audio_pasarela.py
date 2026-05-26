from typing import Dict, Any, Optional

class ModuloAudioPasarela30:
    def __init__(self, voice_id_defecto: str = "cl_male_01"):
        # Guardamos una ID de voz por defecto configurada en el sistema
        self.voice_id_actual = voice_id_defecto

    def establecer_id_voz(self, nueva_voice_id: str):
        """Permite cambiar la voz del sistema dinámicamente (ej. desde ajustes en React)"""
        self.voice_id_actual = nueva_voice_id

    def procesar_entrada_voz(self, texto_transcrito_front: str) -> Dict[str, Any]:
        """
        [Ruta N2S - Entrada]: Recibe el texto transcrito del micrófono.
        """
        return {
            "modo": "N2S",
            "texto_natural": texto_transcrito_front.strip()
        }

    def preparar_salida_voz(self, texto_traducido_backend: str, intencion: str, voice_id_override: Optional[str] = None) -> Dict[str, Any]:
        """
        [Ruta S2N - Salida]: Toma el texto del Módulo 2.0 y la intención del Módulo 1.3.
        Calcula la velocidad, tono y empaqueta la ID de voz para que React lo reproduzca de forma expresiva.
        """
        # 1. Determinar qué ID de voz usar (permite que el frontend mande un override temporal)
        id_voz_final = voice_id_override if voice_id_override else self.voice_id_actual

        # 2. Configuración acústica base (Valores por defecto para modo "enunciativa")
        velocidad = 1.0  # Rango normal en Web Speech API: 0.1 a 10
        tono = 1.0       # Rango normal en Web Speech API: 0 a 2

        # 3. Modulación dinámica de parámetros según la intención lingüística del Módulo 1.3
        if intencion == "imperativa":
            # Las órdenes se gesticulan de forma más rápida, firme y cortante
            velocidad = 1.25
            tono = 0.90       # Tono ligeramente más grave/firme
        elif intencion == "interrogativa":
            # Las preguntas suelen gesticularse a un ritmo normal pero con curva tonal ascendente
            velocidad = 1.05
            tono = 1.15       # Tono un poco más agudo al final (se emula subiendo el pitch general)
        elif intencion == "exclamativa":
            # Expresiones de sorpresa, urgencia o emoción intensa
            velocidad = 1.20
            tono = 1.25       # Tono más agudo/enérgico

        # 4. Construir el payload oficial optimizado para el Frontend
        return {
            "status": "speak",
            "modo": "S2N",
            "payload_audio": {
                "texto": texto_traducido_backend,
                "intencion_aplicada": intencion,
                "configuracion_voz": {
                    "voice_id": id_voz_final,
                    "idioma": "es-CL",
                    "velocidad": round(velocidad, 2),
                    "tono": round(tono, 2)
                }
            }
        }