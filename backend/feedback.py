"""
Feedback para entrenamiento (Módulo de datos).

Cuando el usuario confirma o corrige una oración, se guarda su segmento de
landmarks + las glosas finales, para usarlo a futuro en el entrenamiento de la IA.
POR AHORA NO SE AUTOENTRENA: solo se acumula la información.

- Los frames van a archivos .npz en data/segmentos/ (no se versionan).
- El índice (qué archivo, qué glosas, si fue modificada) va a la tabla 'muestras'.
- Solo se guarda si el usuario dio consentimiento (eso lo verifica main.py).
"""
import os
import json
import time
import uuid
from typing import List, Dict, Any

import numpy as np
import auth

DATA_DIR = os.environ.get("FADE_DATA", "data")
SEG_DIR = os.path.join(DATA_DIR, "segmentos")


def _conn():
    import sqlite3
    c = sqlite3.connect(auth.DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db() -> None:
    os.makedirs(SEG_DIR, exist_ok=True)
    with _conn() as c:
        c.execute(
            """CREATE TABLE IF NOT EXISTS muestras (
                id                 INTEGER PRIMARY KEY AUTOINCREMENT,
                archivo            TEXT NOT NULL,
                glosas_detectadas  TEXT,
                glosas_finales     TEXT,
                modificada         INTEGER DEFAULT 0,
                modalidad          TEXT,
                uid                INTEGER,
                signer_id          TEXT,
                creado             REAL
            )"""
        )


def guardar_muestra(uid: int, frames: np.ndarray, glosas_detectadas: List[str],
                    glosas_finales: List[str], modificada: bool, modalidad: str) -> Dict[str, Any]:
    """Escribe los frames a disco y registra la muestra en el índice."""
    os.makedirs(SEG_DIR, exist_ok=True)
    nombre = f"{int(time.time())}_{uuid.uuid4().hex[:8]}.npz"
    ruta = os.path.join(SEG_DIR, nombre)
    np.savez_compressed(ruta, frames=np.asarray(frames, dtype=np.float32))

    signer_id = f"u{uid}"  # anonimizado: no guardamos el correo junto al segmento
    with _conn() as c:
        c.execute(
            "INSERT INTO muestras (archivo, glosas_detectadas, glosas_finales, modificada, "
            "modalidad, uid, signer_id, creado) VALUES (?,?,?,?,?,?,?,?)",
            (nombre,
             json.dumps(glosas_detectadas, ensure_ascii=False),
             json.dumps(glosas_finales, ensure_ascii=False),
             1 if modificada else 0, modalidad, uid, signer_id, time.time()),
        )
    print(f"[FEEDBACK] Muestra guardada: {nombre} | finales={glosas_finales} | modificada={modificada}")
    return {"archivo": nombre, "glosas_finales": glosas_finales, "modificada": modificada}


def contar() -> int:
    with _conn() as c:
        return c.execute("SELECT COUNT(*) AS n FROM muestras").fetchone()["n"]
