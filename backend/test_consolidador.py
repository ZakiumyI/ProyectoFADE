import time
from consolidador_oracion import ConsolidadorOracion

def ejecutar_pruebas():
    print("=== INICIANDO SIMULACIÓN DE PRUEBAS PARA MÓDULO 1.3 ===")
    
    # 1. Instanciar el consolidador
    consolidador = ConsolidadorOracion()

    # -------------------------------------------------------------------------
    # CASO TEST 1: Simular una oración enunciativa normal ("yo", "comer", "manzana")
    # -------------------------------------------------------------------------
    print("\n--- TEST 1: Oración Enunciativa ---")
    
    # El Módulo 1.2 enviaría la palabra "yo" estabilizada
    consolidador.procesar_evento(concepto="yo", confianza=0.95, intencion="enunciativa")
    
    # Simulamos que por ruido el Módulo 1.2 repite "yo", el 1.3 debería ignorar el duplicado continuo
    consolidador.procesar_evento(concepto="yo", confianza=0.92, intencion="enunciativa")
    
    # Enviamos el resto de la frase
    consolidador.procesar_evento(concepto="comer", confianza=0.88, intencion="enunciativa")
    consolidador.procesar_evento(concepto="manzana", confianza=0.91, intencion="enunciativa")
    
    # Forzamos el cierre enviando un evento de control FINAL_ORACION
    resultado_1 = consolidador.procesar_evento(concepto="FINAL_ORACION", confianza=1.0, intencion="enunciativa")
    
    print(f"Resultado Test 1 obtenido en código:\n{resultado_1}")
    assert resultado_1 is not None, "Error: El test 1 debió retornar el payload consolidado."
    assert resultado_1["glosas"] == ["yo", "comer", "manzana"], "Error: Las glosas no coinciden o tienen duplicados."
    assert resultado_1["intencion_predominante"] == "enunciativa", "Error: Falló la votación de intención."

    # -------------------------------------------------------------------------
    # CASO TEST 2: Votación de Intención ruidosa (Predomina Interrogativa)
    # -------------------------------------------------------------------------
    print("\n--- TEST 2: Votación por Mayoría (Interrogativa) ---")
    
    # El usuario duda al principio (la IA lee enunciativa), pero luego gesticula con énfasis de pregunta
    consolidador.procesar_evento(concepto="tú", confianza=0.85, intencion="enunciativa")
    consolidador.procesar_evento(concepto="ir", confianza=0.90, intencion="interrogativa")
    consolidador.procesar_evento(concepto="casa", confianza=0.94, intencion="interrogativa")
    
    # Cierre de oración por timeout (concepto "NADA")
    resultado_2 = consolidador.procesar_evento(concepto="NADA", confianza=1.0, intencion="interrogativa")
    
    print(f"Resultado Test 2 obtenido en código:\n{resultado_2}")
    assert resultado_2 is not None
    # Hubo 2 votos interrogativos contra 1 enunciativo. Debe ganar interrogativa.
    assert resultado_2["intencion_predominante"] == "interrogativa", "Error: La votación por mayoría falló."
    assert resultado_2["metatada_consolidacion"]["confianza_intencion"] == 0.67, "Error: El cálculo del ratio falló."

    # -------------------------------------------------------------------------
    # CASO TEST 3: Inmunidad al ruido / Stack vacío
    # -------------------------------------------------------------------------
    print("\n--- TEST 3: Evitar colapsos por frames vacíos o ruidosos ---")
    
    # Si la confianza es baja (< 0.80), el Módulo 1.3 debe ignorar el evento por completo
    consolidador.procesar_evento(concepto="hola", confianza=0.45, intencion="enunciativa")
    
    # Si se gatilla un cierre prematuro con el stack vacío, debe retornar None con gracia en vez de romperse
    resultado_3 = consolidador.procesar_evento(concepto="FINAL_ORACION", confianza=1.0, intencion="enunciativa")
    
    print(f"Resultado Test 3 (Esperado: None): {resultado_3}")
    assert resultado_3 is None, "Error: Si el stack estaba vacío, debió retornar None."

    print("\n✅ ¡TODOS LOS TEST PASARON EXITOSAMENTE! El módulo 1.3 es robusto.")

if __name__ == "__main__":
    ejecutar_pruebas()