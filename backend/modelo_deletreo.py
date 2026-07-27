"""
Modelo del clasificador de deletreo (letra desde los 63 features de la mano).

Contiene:
  - MLPDeletreo: la red (definición de la "receta").
  - ClasificadorDeletreo: envoltura de INFERENCIA que carga los pesos entrenados y
    clasifica una mano, devolviendo {letra, confianza}. Esto es lo que usará el
    InterpreteReal como "cabeza de deletreo".
"""
import numpy as np
import torch
import torch.nn as nn

from preprocesador_mano import DIM_MANO


class MLPDeletreo(nn.Module):
    def __init__(self, dim_entrada: int = DIM_MANO, n_clases: int = 26,
                 oculto: int = 128, dropout: float = 0.3):
        super().__init__()
        self.red = nn.Sequential(
            nn.Linear(dim_entrada, oculto), nn.ReLU(), nn.Dropout(dropout),
            nn.Linear(oculto, oculto), nn.ReLU(), nn.Dropout(dropout),
            nn.Linear(oculto, n_clases),
        )

    def forward(self, x):
        return self.red(x)  # devuelve logits (sin softmax)


class ClasificadorDeletreo:
    """Carga un modelo entrenado y clasifica manos. Usado en inferencia."""
    def __init__(self, ruta_pesos: str, device: str = "cpu"):
        ckpt = torch.load(ruta_pesos, map_location=device)
        self.clases = list(ckpt["clases"])
        self.temperatura = float(ckpt.get("temperatura", 1.0))
        self.modelo = MLPDeletreo(
            dim_entrada=ckpt["dim_entrada"], n_clases=len(self.clases), oculto=ckpt["oculto"]
        )
        self.modelo.load_state_dict(ckpt["pesos"])
        self.modelo.eval()
        self.device = device

    def clasificar(self, features_mano) -> dict:
        """features_mano: vector (63,) de preprocesador_mano.procesar_mano()."""
        x = torch.as_tensor(np.asarray(features_mano, dtype=np.float32)).unsqueeze(0)
        with torch.no_grad():
            # La temperatura calibra la confianza (para la opción C a futuro)
            probs = torch.softmax(self.modelo(x) / self.temperatura, dim=1)[0]
        idx = int(probs.argmax())
        return {"letra": self.clases[idx], "confianza": float(probs[idx])}
