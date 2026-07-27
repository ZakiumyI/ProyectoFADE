"""
Simulador del Módulo 1.2 (prueba del pipeline S2N con confirmación).

Se autentica, da consentimiento (para probar el guardado de feedback), conecta el
WebSocket y transmite frames dummy. Cuando el backend avisa "oracion_lista":
  - 1ª oración: la confirma SIN cambios (feedback modificada=False).
  - 2ª oración: la CORRIGE (feedback modificada=True) y termina.

Requiere el servidor corriendo:  uvicorn main:app --reload
"""
import asyncio
import json
import random
import time
import urllib.request
import urllib.error
import websockets

API = "http://127.0.0.1:8000"
WS = "ws://127.0.0.1:8000/ws/senas"
EMAIL = "test@fade.cl"
CLAVE = "clave123"
FPS = 20


def _post(ruta, payload, token=None):
    data = json.dumps(payload).encode()
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    metodo = "PUT" if ruta.startswith("/auth/consentimiento") else "POST"
    req = urllib.request.Request(API + ruta, data=data, headers=headers, method=metodo)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def preparar_usuario():
    try:
        tok = _post("/auth/login", {"email": EMAIL, "password": CLAVE})["token"]
    except urllib.error.HTTPError:
        print(f"[SIM] Registrando '{EMAIL}'...")
        tok = _post("/auth/registrar", {"email": EMAIL, "password": CLAVE})["token"]
    # Consentimiento para que el feedback se guarde
    _post("/auth/consentimiento", {"acepta_terminos": True, "consiente_datos": True}, token=tok)
    return tok


def frame_dummy(ts):
    return {"timestamp": ts, "data": [round(random.uniform(-1, 1), 4) for _ in range(1629)]}


async def stream_infinito(ws):
    t0 = time.time()
    try:
        while True:
            await ws.send(json.dumps(frame_dummy((time.time() - t0) * 1000.0)))
            await asyncio.sleep(1.0 / FPS)
    except asyncio.CancelledError:
        pass


async def correr():
    token = preparar_usuario()
    print("[SIM] Token + consentimiento listos. Conectando...")
    async with websockets.connect(f"{WS}?token={token}") as ws:
        streamer = asyncio.create_task(stream_infinito(ws))
        listas = 0
        try:
            async for raw in ws:
                msg = json.loads(raw)
                st = msg.get("status")
                if st == "glosa_capturada":
                    print(f"  glosa -> {msg['glosa']:10s} stack={msg['stack']}")
                elif st == "oracion_lista":
                    listas += 1
                    if listas == 1:
                        print(f"[LISTA #{listas}] {msg['glosas']} ({msg['modalidad']}) -> CONFIRMO sin cambios")
                        await ws.send(json.dumps({"tipo": "control", "accion": "confirmar",
                                                  "glosas_finales": msg["glosas"], "modificada": False}))
                    else:
                        corregida = msg["glosas"][:-1] + ["perro"]
                        print(f"[LISTA #{listas}] {msg['glosas']} -> CORRIJO a {corregida}")
                        await ws.send(json.dumps({"tipo": "control", "accion": "confirmar",
                                                  "glosas_finales": corregida, "modificada": True}))
                elif st == "speak":
                    print(f"[VOZ] \"{msg['payload_audio']['texto']}\"")
                    if listas >= 2:
                        break
                    await ws.send(json.dumps({"tipo": "control", "accion": "grabar_nuevo"}))
        finally:
            streamer.cancel()
    print("[SIM] Terminado.")


if __name__ == "__main__":
    asyncio.run(correr())
