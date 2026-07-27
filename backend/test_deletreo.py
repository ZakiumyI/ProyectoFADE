"""Verifica que el deletreo se acumule y se arme como UNA sola palabra."""
import time
import numpy as np
from consolidador_oracion import ConsolidadorOracion
from interprete_senas import InterpreteFalso
from sesion_captura import SesionCaptura


def _frame():
    return np.random.uniform(-1, 1, size=1629).astype(np.float32)


def capturar(sesion, max_frames=800):
    letras_vistas = []
    for _ in range(max_frames):
        ev = sesion.ingerir_frame(_frame())
        if ev is None:
            time.sleep(0.003)
            continue
        if ev["tipo"] == "letra":
            letras_vistas.append(list(ev["letras"]))
        elif ev["tipo"] == "lista":
            return ev["payload"], letras_vistas
        time.sleep(0.003)
    return None, letras_vistas


def main():
    # La 3ª oración del guion es: yo, nombre, deletreo("ana")
    interprete = InterpreteFalso()
    interprete.idx_oracion = 2  # saltamos a la oración con deletreo
    sesion = SesionCaptura(interprete, ConsolidadorOracion(),
                           ventana=5, paso=2, timeout_reposo_seg=0.4, deletreo_fin_seg=0.15)

    payload, letras = capturar(sesion)
    print("Progresión del deletreo:", letras)
    print("Glosas finales:", payload["glosas"] if payload else None)

    assert payload is not None, "Debió cerrar la oración"
    # 'ana' entra como UNA sola glosa, no como a/n/a sueltas
    assert payload["glosas"] == ["yo", "nombre", "ana"], payload["glosas"]
    # Y en vivo se vio crecer la palabra letra a letra
    assert letras and letras[-1] == ["a", "n", "a"], letras
    print("\n✅ El deletreo se acumuló y se armó como 'ana' (una sola palabra).")


if __name__ == "__main__":
    main()
