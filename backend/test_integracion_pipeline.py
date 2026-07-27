"""
Integración del pipeline con confirmación.
Verifica: cierre por timeout -> evento 'lista' -> confirmar/corregir -> traducción.
"""
import unittest
import time
import numpy as np

from consolidador_oracion import ConsolidadorOracion
from interprete_senas import InterpreteFalso, GUION_DEFECTO
from sesion_captura import SesionCaptura
from traductor_central import TraductorCentral20


def _frame():
    return np.random.uniform(-1, 1, size=1629).astype(np.float32)


class TestPipeline(unittest.IsolatedAsyncioTestCase):

    def _nueva_sesion(self):
        return SesionCaptura(InterpreteFalso(), ConsolidadorOracion(),
                             ventana=5, paso=2, timeout_reposo_seg=0.3)

    def _capturar_hasta_lista(self, sesion):
        """Alimenta frames hasta obtener el evento 'lista'; devuelve su payload."""
        for _ in range(400):
            ev = sesion.ingerir_frame(_frame())
            if ev is not None and ev["tipo"] == "lista":
                return ev["payload"]
            time.sleep(0.005)
        return None

    async def test_confirmar_sin_cambios_traduce(self):
        sesion = self._nueva_sesion()
        traductor = TraductorCentral20()

        payload = self._capturar_hasta_lista(sesion)
        self.assertIsNotNone(payload, "La oración debió cerrar por timeout")
        self.assertEqual(payload["glosas"], GUION_DEFECTO[0]["glosas"])  # yo/comer/manzana

        # Confirmar sin cambios
        res = sesion.confirmar(glosas_finales=None, modificada=False)
        self.assertFalse(res["modificada"])
        self.assertEqual(res["glosas_finales"], GUION_DEFECTO[0]["glosas"])
        self.assertEqual(res["frames"].shape[1], 1629)  # el segmento va para el feedback

        traduccion = await traductor.procesar_solicitud_traduccion(res["payload_final"])
        self.assertIn("manzana", traduccion["resultado"])

    async def test_corregir_cambia_glosas_finales(self):
        sesion = self._nueva_sesion()
        self._capturar_hasta_lista(sesion)

        corregidas = ["yo", "comer", "pan"]
        res = sesion.confirmar(glosas_finales=corregidas, modificada=True)
        self.assertTrue(res["modificada"])
        self.assertEqual(res["glosas_detectadas"], GUION_DEFECTO[0]["glosas"])
        self.assertEqual(res["glosas_finales"], corregidas)
        self.assertEqual(res["payload_final"]["glosas"], corregidas)

    async def test_grabar_nuevo_avanza_de_oracion(self):
        sesion = self._nueva_sesion()
        p1 = self._capturar_hasta_lista(sesion)
        sesion.confirmar(None, False)
        sesion.grabar_nuevo()
        p2 = self._capturar_hasta_lista(sesion)

        self.assertEqual(p1["glosas"], GUION_DEFECTO[0]["glosas"])
        self.assertEqual(p2["glosas"], GUION_DEFECTO[1]["glosas"])  # avanzó

    async def test_n2s_texto_a_glosas(self):
        traductor = TraductorCentral20()
        res = await traductor.procesar_solicitud_traduccion(
            {"modo": "N2S", "texto_natural": "¿Vas a ir a tu casa?"})
        self.assertEqual(res["intencion_detectada"], "interrogativa")
        self.assertIn("CASA", res["glosas_resultado"])


if __name__ == "__main__":
    unittest.main()
