"""
Servidor FADE - Orquestador del pipeline + capa HTTP de autenticación.

  HTTP (petición/respuesta):        login, registro, perfil, preferencia de voz.
  WebSocket (tiempo real):          la sala S2N (frames) y N2S (voz), autenticada por token.

El WebSocket exige ?token=... válido. Cada conexión tiene su propio pipeline
(intérprete + consolidador + sesión) y su respuesta vuelve SOLO a ese cliente.
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Header, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json

import auth
import diccionario
import feedback
from procesador_tramas import ProcesadorTramas11
from consolidador_oracion import ConsolidadorOracion
from sesion_captura import SesionCaptura
from interprete_senas import InterpreteFalso
from traductor_central import TraductorCentral20
from modulo_audio_pasarela import ModuloAudioPasarela30

USAR_INTERPRETE_FALSO = False  # cambiar cuando exista el modelo real (Módulo 1.2)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

# Módulos sin estado por-conexión: se comparten.
procesador_1_1 = ProcesadorTramas11()
traductor_2_0 = TraductorCentral20()


@app.on_event("startup")
def _startup():
    auth.init_db()
    diccionario.init_db()
    feedback.init_db()


def crear_interprete():
    if USAR_INTERPRETE_FALSO:
        return InterpreteFalso()
    # Import perezoso: solo carga torch/modelo si de verdad usamos el intérprete real.
    from interprete_real import InterpreteReal
    return InterpreteReal()


# =====================================================================
# HTTP: Autenticación y perfil
# =====================================================================
class Credenciales(BaseModel):
    email: str
    password: str

class VozBody(BaseModel):
    voice_id: str

class ConsentimientoBody(BaseModel):
    acepta_terminos: bool
    consiente_datos: bool = False

class ConceptoBody(BaseModel):
    glosa: str
    texto: str | None = None

class EstadoBody(BaseModel):
    estado: str


def usuario_actual(authorization: str = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Falta el token de sesión.")
    payload = auth.validar_token(authorization[7:])
    if not payload:
        raise HTTPException(status_code=401, detail="Token inválido o expirado.")
    return payload


@app.post("/auth/registrar")
def http_registrar(cred: Credenciales):
    try:
        return auth.registrar(cred.email, cred.password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/auth/login")
def http_login(cred: Credenciales):
    try:
        return auth.iniciar_sesion(cred.email, cred.password)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))


@app.get("/auth/perfil")
def http_perfil(user: dict = Depends(usuario_actual)):
    u = auth.obtener_usuario(user["uid"])
    if not u:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    return u


@app.put("/auth/voz")
def http_voz(body: VozBody, user: dict = Depends(usuario_actual)):
    auth.actualizar_voz(user["uid"], body.voice_id)
    return {"voice_id": body.voice_id}


@app.put("/auth/consentimiento")
def http_consentimiento(body: ConsentimientoBody, user: dict = Depends(usuario_actual)):
    try:
        return auth.registrar_consentimiento(user["uid"], body.acepta_terminos, body.consiente_datos)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# =====================================================================
# HTTP: Diccionario de conceptos
# =====================================================================
@app.get("/diccionario")
def http_diccionario(estado: str | None = None, user: dict = Depends(usuario_actual)):
    return {"conceptos": diccionario.listar(estado)}


@app.post("/diccionario")
def http_agregar_concepto(body: ConceptoBody, user: dict = Depends(usuario_actual)):
    try:
        # Las palabras nuevas entran como 'pendiente': se guardan pero no se entrenan aún.
        return diccionario.agregar(body.glosa, body.texto, estado="pendiente")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.put("/diccionario/{concepto_id}/estado")
def http_cambiar_estado(concepto_id: int, body: EstadoBody, user: dict = Depends(usuario_actual)):
    try:
        return diccionario.cambiar_estado(concepto_id, body.estado)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# =====================================================================
# WebSocket: sala en tiempo real (autenticada)
# =====================================================================
@app.websocket("/ws/senas")
async def websocket_endpoint(websocket: WebSocket):
    token = websocket.query_params.get("token")
    sesion_token = auth.validar_token(token) if token else None
    if not sesion_token:
        await websocket.close(code=1008)  # policy violation: sin sesión válida
        return

    await websocket.accept()
    usuario = auth.obtener_usuario(sesion_token["uid"])
    voz_inicial = usuario["voice_id"] if usuario else auth.VOZ_DEFECTO
    consiente_datos = bool(usuario and usuario.get("consiente_datos"))
    print(f"[INFO] Cliente conectado: {sesion_token.get('email')} | consiente_datos={consiente_datos}")

    # Estado exclusivo de ESTA conexión
    interprete = crear_interprete()
    consolidador = ConsolidadorOracion()
    sesion = SesionCaptura(interprete, consolidador)
    pasarela_audio = ModuloAudioPasarela30(voice_id_defecto=voz_inicial)

    try:
        while True:
            data_cruda = await websocket.receive_text()
            try:
                evento = json.loads(data_cruda)
            except Exception:
                continue

            # ---- 1) N2S: voz -> glosas LSCh ----
            if evento.get("modo") == "N2S":
                payload_n2s = pasarela_audio.procesar_entrada_voz(evento.get("texto_natural", ""))
                resultado = await traductor_2_0.procesar_solicitud_traduccion(payload_n2s)
                await websocket.send_json(resultado)
                continue

            # ---- 2) Controles de la sala ----
            if evento.get("tipo") == "control":
                accion = evento.get("accion")
                if accion == "grabar_nuevo":
                    sesion.grabar_nuevo()
                    await websocket.send_json({"status": "listo_para_capturar"})
                elif accion == "seleccionar_voz":
                    voice_id = evento.get("voice_id", auth.VOZ_DEFECTO)
                    pasarela_audio.establecer_id_voz(voice_id)
                    auth.actualizar_voz(sesion_token["uid"], voice_id)  # persistimos la preferencia
                    await websocket.send_json({"status": "voz_actualizada", "voice_id": voice_id})
                elif accion == "confirmar":
                    # El usuario perfiló la oración: correcta (sin cambios) o corregida
                    res = sesion.confirmar(evento.get("glosas_finales"), evento.get("modificada", False))
                    if res is None:
                        continue
                    # Guardar feedback SOLO si dio consentimiento (Ley 21.719)
                    if consiente_datos:
                        feedback.guardar_muestra(
                            uid=sesion_token["uid"], frames=res["frames"],
                            glosas_detectadas=res["glosas_detectadas"],
                            glosas_finales=res["glosas_finales"],
                            modificada=res["modificada"], modalidad=res["modalidad"],
                        )
                    # Traducir las GLOSAS FINALES y despachar la voz
                    traduccion = await traductor_2_0.procesar_solicitud_traduccion(res["payload_final"])
                    payload_audio = pasarela_audio.preparar_salida_voz(
                        texto_traducido_backend=traduccion["resultado"],
                        intencion=res["modalidad"],
                    )
                    payload_audio["payload_audio"]["glosas"] = res["glosas_finales"]  # para el historial
                    print(f"[MÓDULO 3.0] Despachando -> {payload_audio['payload_audio']['texto']}")
                    await websocket.send_json(payload_audio)
                elif accion == "descartar":
                    sesion.descartar()
                    await websocket.send_json({"status": "descartada"})
                elif accion == "iniciar_deletreo":
                    sesion.iniciar_deletreo()
                    await websocket.send_json({"status": "modo_deletreo", "activo": True})
                elif accion == "terminar_deletreo":
                    ev = sesion.terminar_deletreo()
                    if ev:
                        await websocket.send_json({"status": "glosa_capturada",
                                                   "glosa": ev["glosa"], "stack": ev["stack"]})
                    await websocket.send_json({"status": "modo_deletreo", "activo": False})
                continue

            # ---- 3) S2N: frames de MediaPipe (1629 floats) ----
            vector_np, _ = procesador_1_1.procesar_json_crudo(data_cruda)
            if vector_np is None:
                continue

            evento_sesion = sesion.ingerir_frame(vector_np)
            if evento_sesion is None:
                continue

            if evento_sesion["tipo"] == "glosa":
                # Concepto recién capturado (palabra o palabra deletreada ya armada)
                await websocket.send_json({
                    "status": "glosa_capturada",
                    "glosa": evento_sesion["glosa"],
                    "stack": evento_sesion["stack"],
                })
                continue

            if evento_sesion["tipo"] == "letra":
                # Deletreo en progreso: letras acumuladas hasta ahora
                await websocket.send_json({
                    "status": "deletreo_parcial",
                    "letras": evento_sesion["letras"],
                })
                continue

            # tipo == "lista": la oración cerró -> se envía para que el usuario la perfile
            payload_det = evento_sesion["payload"]
            await websocket.send_json({
                "status": "oracion_lista",
                "glosas": payload_det["glosas"],
                "modalidad": payload_det["intencion_predominante"],
            })

    except WebSocketDisconnect:
        print(f"[INFO] Cliente desconectado: {sesion_token.get('email')}")
    except Exception as e:
        print(f"[ERROR] Fallo en el bucle WS: {e}")
