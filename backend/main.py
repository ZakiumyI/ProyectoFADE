from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import json
from typing import List

# Importación de todos los módulos especializados del proyecto FADE
from procesador_tramas import ProcesadorTramas11
from consolidador_oracion import ConsolidadorOracion
from traductor_central import TraductorCentral20
from modulo_audio_pasarela import ModuloAudioPasarela30

# =====================================================================
# CONFIGURACIÓN GLOBAL DEL PIPELINE
# =====================================================================
# 🟢 True:  Procesa las matrices de MediaPipe en tiempo real (Cámara).
# 🔴 False: Ignora la cámara por completo. Permite testear el inyector conceptual en React de forma aislada.
MODO_PRODUCCION_ACTIVO = False

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass 

manager = ConnectionManager()

# Instanciamos la artillería completa del pipeline
procesador_1_1 = ProcesadorTramas11()
consolidador_1_3 = ConsolidadorOracion()
traductor_2_0 = TraductorCentral20()
pasarela_audio_3_0 = ModuloAudioPasarela30(voice_id_defecto="Google Español")

@app.websocket("/ws/senas")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    print(f"\n[INFO] ¡Cliente conectado! MODO_PRODUCCION_ACTIVO = {MODO_PRODUCCION_ACTIVO}")
    
    try:
        while True:
            data_cruda = await websocket.receive_text()
            
            try:
                evento = json.loads(data_cruda)
            except Exception:
                continue

            # 🛠️ FILTRO INTERRUPTOR: Si la producción está apagada, matamos el tráfico de MediaPipe en la entrada
            if not MODO_PRODUCCION_ACTIVO:
                if "data" in evento or "coordenadas" in evento or "frames" in evento:
                    # Es una trama de la cámara web, la descartamos en silencio para que no ensucie el stack
                    continue

            # =====================================================================
            # 1. CASO FLUJO INVERSO (N2S): Entrada de texto desde el micrófono
            # =====================================================================
            if evento.get("modo") == "N2S":
                texto_entrada = evento.get("texto_natural", "")
                print(f"\n[MÓDULO 3.0] Entrada de voz detectada (N2S): '{texto_entrada}'")
                
                payload_n2s = pasarela_audio_3_0.procesar_entrada_voz(texto_entrada)
                resultado_glosas = await traductor_2_0.procesar_solicitud_traduccion(payload_n2s)
                
                await manager.broadcast(resultado_glosas)
                continue  

            # =====================================================================
            # 2. CASO SIMULACIÓN / PANEL INTEGRADO EN FRONTEND
            # =====================================================================
            if "concepto" in evento and "coordenadas" not in evento and "frames" not in evento:
                concepto_ia = evento.get("concepto")
                confianza_ia = evento.get("confianza", 1.0)
                intencion_ia = evento.get("intencion", "enunciativa")
                
                # Inyección directa al Módulo 1.3
                oracion_consolidada = consolidador_1_3.procesar_evento(
                    concepto=concepto_ia,
                    confianza=confianza_ia,
                    intencion=intencion_ia
                )
                
                # Si el consolidador devuelve datos es porque llegó "FINAL_ORACION"
                if oracion_consolidada:
                    print(f"\n[MÓDULO 1.3 SIMULADO] Stack completo cerrado: {oracion_consolidada['glosas']}")
                    
                    # MÓDULO 2.0: Traducir arreglo completo
                    resultado_traduccion = await traductor_2_0.procesar_solicitud_traduccion(oracion_consolidada)
                    
                    # MÓDULO 3.0: Modulación acústica
                    payload_audio = pasarela_audio_3_0.preparar_salida_voz(
                        texto_traducido_backend=resultado_traduccion["resultado"],
                        intencion=oracion_consolidada["intencion_predominante"]
                    )
                    
                    print(f"[MÓDULO 3.0 SIMULADO] Despachando frase unificada -> {payload_audio['payload_audio']['texto']}")
                    await manager.broadcast(payload_audio)
                
                continue  # 🔥 CRÍTICO: Evita caer en la zona de MediaPipe de abajo

            # =====================================================================
            # 3. CASO FLUJO PRODUCCIÓN (S2N): Matrices de la cámara (MediaPipe)
            # =====================================================================
            # A esta zona solo se accede si MODO_PRODUCCION_ACTIVO = True
            vector_np, timestamp = procesador_1_1.procesar_json_crudo(data_cruda)
            if vector_np is None:
                continue
                
            muestra_manos = [round(float(n), 4) for n in vector_np[:6]]
            rostro_activo = "SÍ" if vector_np[225] != 0.0 else "NO"
            print(f"[IA COORDENADAS] Tiempo: {timestamp:0.2f}ms | Dim: {vector_np.shape} | Rostro: {rostro_activo} ", end="\r")

            # Mock de producción temporal de señas
            concepto_mock = "NADA" 
            confianza_mock = 0.0
            intencion_mock = "enunciativa"
            
            oracion_consolidada = consolidador_1_3.procesar_evento(
                concepto=concepto_mock,
                confianza=confianza_mock,
                intencion=intencion_mock
            )
            
            if oracion_consolidada:
                resultado_traduccion = await traductor_2_0.procesar_solicitud_traduccion(oracion_consolidada)
                payload_audio = pasarela_audio_3_0.preparar_salida_voz(
                    texto_traducido_backend=resultado_traduccion["resultado"],
                    intencion=oracion_consolidada["intencion_predominante"]
                )
                await manager.broadcast(payload_audio)
                
    except WebSocketDisconnect:
        print("\n[INFO] Cliente desconectado de forma segura.")
        manager.disconnect(websocket)
    except Exception as e:
        print(f"\n[ERROR] Fallo crítico en el bucle del WebSocket: {e}")
        manager.disconnect(websocket)