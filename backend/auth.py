"""
Autenticación FADE (PoC).

Solo stdlib: SQLite para persistir usuarios, pbkdf2 para las contraseñas y un
token firmado con HMAC. La preferencia de voz se guarda por usuario.

⚠️ Esto es suficiente para un PoC, NO para producción. Antes de exponerlo:
   - Servir todo por HTTPS/WSS (el token viaja en claro si no).
   - Definir FADE_SECRET por variable de entorno (no el default de abajo).
   - Agregar rate-limiting y verificación real del correo (enviar enlace).
"""
import sqlite3
import hashlib
import hmac
import os
import json
import time
import base64
import secrets
from typing import Optional, Dict, Any

DB_PATH = os.environ.get("FADE_DB", "fade.db")
SECRET = os.environ.get("FADE_SECRET", "cambia-esta-clave-en-produccion").encode()
TOKEN_TTL = 60 * 60 * 12  # 12 horas
VOZ_DEFECTO = "Google Español"

# Versión vigente de la política de acuerdo. Si se cambia, a los usuarios que
# aceptaron una versión anterior se les vuelve a pedir el consentimiento.
POLITICA_VERSION = "1.0"


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db() -> None:
    with _conn() as c:
        c.execute(
            f"""CREATE TABLE IF NOT EXISTS usuarios (
                id                   INTEGER PRIMARY KEY AUTOINCREMENT,
                email                TEXT UNIQUE NOT NULL,
                pass_hash            TEXT NOT NULL,
                salt                 TEXT NOT NULL,
                voice_id             TEXT DEFAULT '{VOZ_DEFECTO}',
                creado               REAL,
                acepto_terminos      INTEGER DEFAULT 0,
                consiente_datos      INTEGER DEFAULT 0,
                consentimiento_fecha REAL,
                politica_version     TEXT
            )"""
        )
    _migrar()


def _migrar() -> None:
    """Agrega columnas nuevas a bases que fueron creadas con un esquema anterior."""
    nuevas = {
        "acepto_terminos": "INTEGER DEFAULT 0",
        "consiente_datos": "INTEGER DEFAULT 0",
        "consentimiento_fecha": "REAL",
        "politica_version": "TEXT",
    }
    with _conn() as c:
        existentes = {r["name"] for r in c.execute("PRAGMA table_info(usuarios)").fetchall()}
        for col, tipo in nuevas.items():
            if col not in existentes:
                c.execute(f"ALTER TABLE usuarios ADD COLUMN {col} {tipo}")


def _hash_password(password: str, salt: bytes) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return base64.b64encode(dk).decode()


def registrar(email: str, password: str) -> Dict[str, Any]:
    email = (email or "").strip().lower()
    if not email or "@" not in email:
        raise ValueError("Ingresa un correo válido.")
    if len(password or "") < 6:
        raise ValueError("La contraseña debe tener al menos 6 caracteres.")

    salt = secrets.token_bytes(16)
    ph = _hash_password(password, salt)
    try:
        with _conn() as c:
            cur = c.execute(
                "INSERT INTO usuarios (email, pass_hash, salt, voice_id, creado) VALUES (?,?,?,?,?)",
                (email, ph, base64.b64encode(salt).decode(), VOZ_DEFECTO, time.time()),
            )
            uid = cur.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError("Ese correo ya está registrado.")

    return {
        "id": uid, "email": email, "voice_id": VOZ_DEFECTO, "token": crear_token(uid, email),
        "acepto_terminos": 0, "consiente_datos": 0,
        "politica_aceptada": None, "politica_vigente": POLITICA_VERSION,
    }


def iniciar_sesion(email: str, password: str) -> Dict[str, Any]:
    email = (email or "").strip().lower()
    with _conn() as c:
        row = c.execute("SELECT * FROM usuarios WHERE email=?", (email,)).fetchone()
    # Comparación en tiempo constante y mensaje genérico (no revelar si el correo existe)
    if not row or not hmac.compare_digest(
        _hash_password(password, base64.b64decode(row["salt"])), row["pass_hash"]
    ):
        raise ValueError("Correo o contraseña incorrectos.")

    return {
        "id": row["id"], "email": row["email"], "voice_id": row["voice_id"],
        "token": crear_token(row["id"], row["email"]),
        "acepto_terminos": row["acepto_terminos"] or 0,
        "consiente_datos": row["consiente_datos"] or 0,
        "politica_aceptada": row["politica_version"],
        "politica_vigente": POLITICA_VERSION,
    }


def crear_token(uid: int, email: str) -> str:
    payload = {"uid": uid, "email": email, "exp": int(time.time()) + TOKEN_TTL}
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    sig = hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"


def validar_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        body, sig = token.split(".")
        esperado = hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, esperado):
            return None
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        if payload["exp"] < time.time():
            return None
        return payload
    except Exception:
        return None


def obtener_usuario(uid: int) -> Optional[Dict[str, Any]]:
    with _conn() as c:
        row = c.execute(
            "SELECT id, email, voice_id, acepto_terminos, consiente_datos, politica_version "
            "FROM usuarios WHERE id=?", (uid,)
        ).fetchone()
    if not row:
        return None
    u = dict(row)
    u["acepto_terminos"] = u.get("acepto_terminos") or 0
    u["consiente_datos"] = u.get("consiente_datos") or 0
    u["politica_aceptada"] = u.pop("politica_version", None)
    u["politica_vigente"] = POLITICA_VERSION
    return u


def actualizar_voz(uid: int, voice_id: str) -> None:
    with _conn() as c:
        c.execute("UPDATE usuarios SET voice_id=? WHERE id=?", (voice_id, uid))


def registrar_consentimiento(uid: int, acepta_terminos: bool, consiente_datos: bool) -> Dict[str, Any]:
    """
    Guarda el consentimiento del usuario. 'acepta_terminos' es obligatorio para
    usar la app; 'consiente_datos' es el opt-in SEPARADO para entrenar la IA.
    """
    if not acepta_terminos:
        raise ValueError("Debes aceptar los términos para usar la aplicación.")
    with _conn() as c:
        c.execute(
            "UPDATE usuarios SET acepto_terminos=?, consiente_datos=?, "
            "consentimiento_fecha=?, politica_version=? WHERE id=?",
            (1, 1 if consiente_datos else 0, time.time(), POLITICA_VERSION, uid),
        )
    return {
        "acepto_terminos": 1,
        "consiente_datos": 1 if consiente_datos else 0,
        "politica_aceptada": POLITICA_VERSION,
        "politica_vigente": POLITICA_VERSION,
    }
