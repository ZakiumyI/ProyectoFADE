"""
Diccionario de conceptos (Módulo de datos).

Es la colección de palabras/glosas que maneja la aplicación. Cada concepto tiene
un ESTADO de desarrollo:

    pendiente   -> propuesto; aún sin ejemplos suficientes o sin entrenar.
    en_proceso  -> recolectando ejemplos / en entrenamiento.
    listo       -> entrenado y activo (es una clase de salida del modelo).

Vive en la misma base SQLite que auth (fade.db), en la tabla 'conceptos'.
Los segmentos de landmarks NO van aquí: irán a archivos en data/ con un índice
en la base cuando construyamos el módulo de recolección.
"""
import sqlite3
import time
from typing import List, Dict, Any, Optional

import auth  # reutilizamos la ruta de la base

ESTADOS = ("pendiente", "en_proceso", "listo")

# Vocabulario inicial (el del guion). Estados ilustrativos para ver los tres
# valores en la UI; con el modelo real, todo parte en 'pendiente'.
SEED = [
    ("yo", "listo"), ("comer", "listo"), ("manzana", "listo"),
    ("tú", "en_proceso"), ("ir", "en_proceso"), ("casa", "en_proceso"),
    ("silencio", "pendiente"), ("sentar", "pendiente"), ("gustar", "pendiente"),
    ("ver", "pendiente"), ("quizás", "pendiente"), ("mañana", "pendiente"),
    ("llover", "pendiente"), ("ojalá", "pendiente"), ("aprobar", "pendiente"),
    ("examen", "pendiente"), ("dar", "pendiente"), ("agua", "pendiente"),
    ("nombre", "pendiente"), ("cuál", "pendiente"),
]


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(auth.DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db() -> None:
    with _conn() as c:
        # ¿La tabla ya existía? Si no, la creamos y sembramos el vocabulario inicial.
        # (Si ya existía y quedó vacía por un 'vaciar', NO se vuelve a sembrar.)
        existia = c.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='conceptos'"
        ).fetchone()
        c.execute(
            """CREATE TABLE IF NOT EXISTS conceptos (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                glosa       TEXT UNIQUE NOT NULL,
                texto       TEXT,
                estado      TEXT NOT NULL DEFAULT 'pendiente',
                creado      REAL,
                actualizado REAL
            )"""
        )
        if not existia:
            ahora = time.time()
            c.executemany(
                "INSERT INTO conceptos (glosa, estado, creado, actualizado) VALUES (?,?,?,?)",
                [(g, e, ahora, ahora) for g, e in SEED],
            )


def listar(estado: Optional[str] = None) -> List[Dict[str, Any]]:
    with _conn() as c:
        if estado:
            rows = c.execute("SELECT * FROM conceptos WHERE estado=? ORDER BY glosa", (estado,)).fetchall()
        else:
            rows = c.execute("SELECT * FROM conceptos ORDER BY glosa").fetchall()
    return [dict(r) for r in rows]


def obtener(glosa: str) -> Optional[Dict[str, Any]]:
    with _conn() as c:
        row = c.execute("SELECT * FROM conceptos WHERE glosa=?", (glosa.strip().lower(),)).fetchone()
    return dict(row) if row else None


def agregar(glosa: str, texto: Optional[str] = None, estado: str = "pendiente") -> Dict[str, Any]:
    glosa = (glosa or "").strip().lower()
    if not glosa:
        raise ValueError("La glosa no puede estar vacía.")
    if estado not in ESTADOS:
        raise ValueError(f"Estado inválido. Debe ser uno de: {', '.join(ESTADOS)}.")
    ahora = time.time()
    try:
        with _conn() as c:
            cur = c.execute(
                "INSERT INTO conceptos (glosa, texto, estado, creado, actualizado) VALUES (?,?,?,?,?)",
                (glosa, texto, estado, ahora, ahora),
            )
            cid = cur.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError(f"El concepto '{glosa}' ya existe en el diccionario.")
    return {"id": cid, "glosa": glosa, "texto": texto, "estado": estado}


def cambiar_estado(concepto_id: int, nuevo_estado: str) -> Dict[str, Any]:
    if nuevo_estado not in ESTADOS:
        raise ValueError(f"Estado inválido. Debe ser uno de: {', '.join(ESTADOS)}.")
    with _conn() as c:
        cur = c.execute(
            "UPDATE conceptos SET estado=?, actualizado=? WHERE id=?",
            (nuevo_estado, time.time(), concepto_id),
        )
        if cur.rowcount == 0:
            raise ValueError("Concepto no encontrado.")
    return {"id": concepto_id, "estado": nuevo_estado}


def cambiar_estado_por_glosa(glosa: str, nuevo_estado: str) -> Dict[str, Any]:
    if nuevo_estado not in ESTADOS:
        raise ValueError(f"Estado inválido. Debe ser uno de: {', '.join(ESTADOS)}.")
    glosa = (glosa or "").strip().lower()
    with _conn() as c:
        cur = c.execute(
            "UPDATE conceptos SET estado=?, actualizado=? WHERE glosa=?",
            (nuevo_estado, time.time(), glosa),
        )
        if cur.rowcount == 0:
            raise ValueError(f"El concepto '{glosa}' no existe.")
    return {"glosa": glosa, "estado": nuevo_estado}


def eliminar(glosa: str) -> None:
    glosa = (glosa or "").strip().lower()
    with _conn() as c:
        cur = c.execute("DELETE FROM conceptos WHERE glosa=?", (glosa,))
        if cur.rowcount == 0:
            raise ValueError(f"El concepto '{glosa}' no existe.")


def vaciar() -> int:
    """Borra TODOS los conceptos (para cargar los reales desde cero). Devuelve cuántos borró."""
    with _conn() as c:
        cur = c.execute("DELETE FROM conceptos")
        return cur.rowcount
