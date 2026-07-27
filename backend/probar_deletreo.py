"""
Prueba rápida del clasificador de deletreo entrenado.
Carga el modelo y clasifica algunas manos del set de test, mostrando la confianza.

Uso: python probar_deletreo.py
"""
import numpy as np
from modelo_deletreo import ClasificadorDeletreo

clf = ClasificadorDeletreo("modelos/modelo_deletreo.pt")
d = np.load("data/deletreo/deletreo.npz", allow_pickle=True)
X, y, clases = d["X_test"], d["y_test"], [str(c) for c in d["clases"]]

aciertos = 0
print("Ejemplos (predicho vs real | confianza):")
for i in range(min(15, len(y))):
    r = clf.clasificar(X[i])
    real = clases[y[i]]
    ok = "✓" if r["letra"] == real else "✗"
    if r["letra"] == real:
        aciertos += 1
    print(f"  {ok} {r['letra']} vs {real} | conf {r['confianza']:.2f}")

# exactitud global sobre todo el test
tot_ok = sum(1 for i in range(len(y)) if clf.clasificar(X[i])["letra"] == clases[y[i]])
print(f"\nExactitud en test: {tot_ok}/{len(y)} = {tot_ok/len(y):.3f}")
