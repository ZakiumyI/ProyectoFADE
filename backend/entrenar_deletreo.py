"""
Entrenamiento del clasificador de deletreo (paso 2b).

Lee data/deletreo/deletreo.npz (lo genera extraer_deletreo.py), entrena un MLP y
guarda los pesos en modelos/modelo_deletreo.pt.

Maneja el desbalance de clases de dos formas:
  - Ponderación: la pérdida "pesa" más las letras con pocos ejemplos.
  - Aumento (jitter): agrega ruido pequeño a los landmarks en cada época, para
    que el modelo generalice y no memorice las muestras escasas.

Y calibra la confianza (temperature scaling) sobre el set de validación, que es
lo que la opción C necesitará más adelante para comparar confianzas.

Uso:
    python entrenar_deletreo.py                 # valores por defecto
    python entrenar_deletreo.py --epocas 80 --jitter 0.02
"""
import os
import argparse
import numpy as np
import torch
import torch.nn as nn

from modelo_deletreo import MLPDeletreo
from preprocesador_mano import DIM_MANO


def cargar(ruta):
    d = np.load(ruta, allow_pickle=True)
    clases = [str(c) for c in d["clases"]]
    def get(split):
        return d[f"X_{split}"].astype(np.float32), d[f"y_{split}"].astype(np.int64)
    return clases, get("train"), get("valid"), get("test")


def pesos_clases(y, n_clases):
    conteo = np.bincount(y, minlength=n_clases).astype(np.float32)
    conteo[conteo == 0] = 1.0
    w = len(y) / (n_clases * conteo)  # inverso de la frecuencia
    return torch.tensor(w, dtype=torch.float32)


def ajustar_temperatura(modelo, Xv, yv):
    """Encuentra la temperatura T que mejor calibra las confianzas en validación."""
    modelo.eval()
    with torch.no_grad():
        logits = modelo(Xv)
    T = torch.nn.Parameter(torch.ones(1))
    opt = torch.optim.LBFGS([T], lr=0.01, max_iter=60)
    nll = nn.CrossEntropyLoss()
    def paso():
        opt.zero_grad()
        loss = nll(logits / T.clamp(min=1e-3), yv)
        loss.backward()
        return loss
    opt.step(paso)
    return float(T.detach().clamp(min=1e-3))


def exactitud(modelo, X, y):
    modelo.eval()
    with torch.no_grad():
        pred = modelo(X).argmax(1)
    return (pred == y).float().mean().item(), pred


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", default="data/deletreo/deletreo.npz")
    ap.add_argument("--salida", default="modelos/modelo_deletreo.pt")
    ap.add_argument("--epocas", type=int, default=80)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--oculto", type=int, default=128)
    ap.add_argument("--jitter", type=float, default=0.02)
    ap.add_argument("--batch", type=int, default=64)
    args = ap.parse_args()

    torch.manual_seed(0); np.random.seed(0)
    clases, (Xtr, ytr), (Xva, yva), (Xte, yte) = cargar(args.datos)
    n = len(clases)
    print(f"Clases: {n} | train {len(ytr)} | valid {len(yva)} | test {len(yte)}")

    Xtr_t = torch.tensor(Xtr); ytr_t = torch.tensor(ytr)
    Xva_t = torch.tensor(Xva); yva_t = torch.tensor(yva)
    Xte_t = torch.tensor(Xte); yte_t = torch.tensor(yte)

    modelo = MLPDeletreo(dim_entrada=DIM_MANO, n_clases=n, oculto=args.oculto)
    opt = torch.optim.Adam(modelo.parameters(), lr=args.lr, weight_decay=1e-4)
    crit = nn.CrossEntropyLoss(weight=pesos_clases(ytr, n))

    mejor_acc, mejor_estado = 0.0, None
    N = len(ytr_t)
    for ep in range(1, args.epocas + 1):
        modelo.train()
        perm = torch.randperm(N)
        for i in range(0, N, args.batch):
            idx = perm[i:i + args.batch]
            xb = Xtr_t[idx]
            if args.jitter > 0:                       # aumento: ruido pequeño
                xb = xb + torch.randn_like(xb) * args.jitter
            yb = ytr_t[idx]
            opt.zero_grad()
            loss = crit(modelo(xb), yb)
            loss.backward()
            opt.step()

        acc_va, _ = exactitud(modelo, Xva_t, yva_t)
        if acc_va >= mejor_acc:
            mejor_acc = acc_va
            mejor_estado = {k: v.clone() for k, v in modelo.state_dict().items()}
        if ep % 10 == 0 or ep == 1:
            print(f"  época {ep:3d} | loss {loss.item():.3f} | valid acc {acc_va:.3f}")

    # Restaurar el mejor modelo visto en validación
    modelo.load_state_dict(mejor_estado)
    temp = ajustar_temperatura(modelo, Xva_t, yva_t)

    acc_te, pred_te = exactitud(modelo, Xte_t, yte_t)
    print(f"\n=== Resultado ===")
    print(f"Mejor valid acc: {mejor_acc:.3f} | test acc: {acc_te:.3f} | temperatura: {temp:.2f}")
    # exactitud por letra (con pinzas en las clases con pocas muestras)
    print("Por letra (test):")
    for c in range(n):
        mask = yte_t == c
        tot = int(mask.sum())
        if tot == 0:
            continue
        ac = (pred_te[mask] == c).float().mean().item()
        aviso = "  ⚠️ pocas muestras" if tot < 5 else ""
        print(f"  {clases[c]}: {ac:.2f} ({tot} muestras){aviso}")

    os.makedirs(os.path.dirname(args.salida), exist_ok=True)
    torch.save({
        "pesos": modelo.state_dict(), "clases": clases,
        "dim_entrada": DIM_MANO, "oculto": args.oculto, "temperatura": temp,
    }, args.salida)
    print(f"\n✅ Modelo guardado en {args.salida}")


if __name__ == "__main__":
    main()
