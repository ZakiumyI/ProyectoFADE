"""
Pruebas del Módulo 1.3 con la nueva API (sin votación de intención).
La modalidad llega una sola vez, en cerrar_oracion().
"""
from consolidador_oracion import ConsolidadorOracion


def ejecutar_pruebas():
    print("=== PRUEBAS MÓDULO 1.3 ===")

    # --- TEST 1: oración normal + anti-rebote de duplicados ---
    print("\n--- TEST 1: Enunciativa con duplicado ---")
    c = ConsolidadorOracion()
    c.agregar_glosa("yo", 0.95)
    c.agregar_glosa("yo", 0.92)          # duplicado consecutivo -> se ignora
    c.agregar_glosa("comer", 0.88)
    c.agregar_glosa("manzana", 0.91)
    r1 = c.cerrar_oracion("enunciativa", 1.0)
    print(f"Resultado: {r1}")
    assert r1 is not None
    assert r1["glosas"] == ["yo", "comer", "manzana"], "Duplicado no filtrado"
    assert r1["intencion_predominante"] == "enunciativa"

    # --- TEST 2: la modalidad la fija el cierre, no una votación ---
    print("\n--- TEST 2: Modalidad interrogativa fijada al cerrar ---")
    c.agregar_glosa("tú", 0.85)
    c.agregar_glosa("ir", 0.90)
    c.agregar_glosa("casa", 0.94)
    r2 = c.cerrar_oracion("interrogativa", 0.9)
    assert r2["intencion_predominante"] == "interrogativa"
    assert r2["metadata_consolidacion"]["confianza_intencion"] == 0.9

    # --- TEST 3: ruido de baja confianza + cierre con stack vacío ---
    print("\n--- TEST 3: Inmunidad al ruido ---")
    c.agregar_glosa("hola", 0.45)        # bajo umbral -> ignorado
    assert not c.tiene_contenido()
    r3 = c.cerrar_oracion("enunciativa", 1.0)
    assert r3 is None, "Stack vacío debe devolver None"

    print("\n✅ TODOS LOS TESTS PASARON.")


if __name__ == "__main__":
    ejecutar_pruebas()
