import unittest
import asyncio
from consolidador_oracion import ConsolidadorOracion
from traductor_central import TraductorCentral20

class TestPipelineIntegracion(unittest.IsolatedAsyncioTestCase):
    
    async def asyncSetUp(self):
        """Inicializa los módulos antes de cada caso de prueba."""
        self.consolidador = ConsolidadorOracion()
        self.traductor = TraductorCentral20()

    async def test_escenario_1_s2n_enunciativa(self):
        print("\n==================================================")
        print("TEST 1: Flujo Completo S2N - Oración Enunciativa")
        print("==================================================")
        
        # 1. Simular ráfaga de entrada desde el clasificador de IA (Módulo 1.2)
        # El usuario seña de forma estable: "yo" -> "comer" -> "manzana"
        self.consolidador.procesar_evento(concepto="yo", confianza=0.95, intencion="enunciativa")
        self.consolidador.procesar_evento(concepto="comer", confianza=0.89, intencion="enunciativa")
        self.consolidador.procesar_evento(concepto="manzana", confianza=0.92, intencion="enunciativa")
        
        # 2. El usuario baja las manos, gatillando el fin de la oración en el Módulo 1.3
        payload_1_3 = self.consolidador.procesar_evento(concepto="FINAL_ORACION", confianza=1.0, intencion="enunciativa")
        
        print(f"[PASO 1] Salida del Consolidador (Módulo 1.3):\n  -> {payload_1_3}")
        
        # Verificaciones del Módulo 1.3
        self.assertIsNotNone(payload_1_3)
        self.assertEqual(payload_1_3["glosas"], ["yo", "comer", "manzana"])
        self.assertEqual(payload_1_3["intencion_predominante"], "enunciativa")

        # 3. Conectar la salida del Módulo 1.3 directamente a la entrada del Módulo 2.0 (Traductor)
        resultado_traduccion = await self.traductor.procesar_solicitud_traduccion(payload_1_3)
        
        print(f"[PASO 2] Salida del Traductor (Módulo 2.0):\n  -> {resultado_traduccion}")
        
        # Verificaciones del Módulo 2.0
        self.assertEqual(resultado_traduccion["status"], "translated")
        self.assertEqual(resultado_traduccion["modo"], "S2N")
        self.assertIn("manzana", resultado_traduccion["resultado"])

    async def test_escenario_2_s2n_votacion_interrogativa(self):
        print("\n==================================================")
        print("TEST 2: Flujo Completo S2N - Votación Interrogativa")
        print("==================================================")
        
        # Simular ráfaga ruidosa donde predomina la expresión facial de pregunta
        self.consolidador.procesar_evento(concepto="tú", confianza=0.85, intencion="enunciativa")
        self.consolidador.procesar_evento(concepto="ir", confianza=0.91, intencion="interrogativa")
        self.consolidador.procesar_evento(concepto="casa", confianza=0.94, intencion="interrogativa")
        
        # Cierre por inactividad / timeout
        payload_1_3 = self.consolidador.procesar_evento(concepto="NADA", confianza=1.0, intencion="interrogativa")
        
        # Conectar al Traductor
        resultado_traduccion = await self.traductor.procesar_solicitud_traduccion(payload_1_3)
        
        print(f"[RESULTADO] Traducción Sintetizada:\n  -> {resultado_traduccion['resultado']}")
        
        # La IA del Módulo 2.0 debió estructurar una pregunta real basándose en la intención
        self.assertEqual(payload_1_3["intencion_predominante"], "interrogativa")
        self.assertTrue(resultado_traduccion["resultado"].startswith("¿"))
        self.assertTrue(resultado_traduccion["resultado"].endswith("?"))

    async def test_escenario_3_n2s_inverso(self):
        print("\n==================================================")
        print("TEST 3: Flujo Inverso N2S - Texto a Glosas")
        print("==================================================")
        
        # 1. Simular entrada de texto desde el teclado o micrófono del Frontend
        payload_frontend = {
            "modo": "N2S",
            "texto_natural": "¡Ayer me comí una manzana sabrosa!"
        }
        
        # 2. El consolidador debe ignorar este evento si se le cruza por error
        intento_consolidador = self.consolidador.procesar_evento(
            concepto="MUESTRA", confianza=0.99, intencion="enunciativa", modo="N2S"
        )
        self.assertIsNone(intento_consolidador, "El consolidador no debería procesar coordenadas en modo N2S.")

        # 3. El Módulo 2.0 procesa el texto directamente, eliminando stop-words y extrayendo la intención
        resultado_glosas = await self.traductor.procesar_solicitud_traduccion(payload_frontend)
        
        print(f"[RESULTADO] Glosas extraídas para el Avatar 3D:\n  -> {resultado_glosas}")
        
        self.assertEqual(resultado_glosas["status"], "translated")
        self.assertEqual(resultado_glosas["modo"], "N2S")
        self.assertEqual(resultado_glosas["intencion_detectada"], "imperativa")
        # Verificar que filtró conectores comunes como "me" o "una"
        self.assertNotIn("ME", resultado_glosas["glosas_resultado"])
        self.assertNotIn("UNA", resultado_glosas["glosas_resultado"])
        self.assertIn("AYER", resultado_glosas["glosas_resultado"])

if __name__ == "__main__":
    unittest.main()