"""
Preprocesador de MANO para el deletreo (compartido por extracción, entrenamiento
e inferencia del clasificador de letras).

Es DISTINTO del preprocesador de cuerpo: aquí no hay hombros. La normalización es
propia de la mano: centra en la muñeca y escala por el tamaño de la mano, para que
dé igual dónde esté la mano en la imagen o qué tan cerca de la cámara.

Sirve para landmarks de las dos fuentes de MediaPipe (tienen la misma topología
de 21 puntos): MediaPipe Hands (en las imágenes) y el bloque de mano del Holistic
(en tiempo real). Por eso entrenamiento e inferencia usan exactamente esto.
"""
import numpy as np

IDX_MUNECA = 0       # wrist
IDX_MEDIO_MCP = 9    # base del dedo medio (referencia estable de tamaño de mano)
DIM_MANO = 63        # 21 puntos * 3


def procesar_mano(landmarks) -> np.ndarray:
    """21 landmarks (x,y,z) -> vector normalizado (63,). Mano ausente -> ceros."""
    pts = np.asarray(landmarks, dtype=np.float32).reshape(21, 3)
    if not np.any(pts != 0.0):
        return np.zeros(DIM_MANO, np.float32)
    muneca = pts[IDX_MUNECA]
    escala = float(np.linalg.norm(pts[IDX_MEDIO_MCP] - muneca))
    if escala < 1e-6:
        escala = 1.0
    return ((pts - muneca) / escala).ravel().astype(np.float32)
