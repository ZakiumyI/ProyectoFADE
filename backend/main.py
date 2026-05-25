from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import json

# Importación de los módulos especializados
from procesador_tramas import ProcesadorTramas11
from consolidador_oracion import ConsolidadorOracion

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instanciamos los motores del pipeline
procesador_1_1 = ProcesadorTramas11()
consolidador_1_3 = ConsolidadorOracion()

@app.websocket("/ws/senas")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("\n[INFO] ¡Frontend conectado exitosamente!")
    
    try:
        while True:
            # Recibir la trama cruda por el cable
            data_cruda = await websocket.receive_text()
            
            # MÓDULO 1.1: Procesamiento y validación estructural
            vector_np, timestamp = procesador_1_1.procesar_json_crudo(data_cruda)
            
            if vector_np is None:
                continue  # Descartar frame corrupto o incompleto
                
            # Telemetría básica de desarrollo en consola
            muestra_manos = [round(float(n), 4) for n in vector_np[:6]]
            rostro_activo = "SÍ" if vector_np[225] != 0.0 else "NO"
            print(f"[IA] Tiempo: {timestamp:0.2f}ms | Dim: {vector_np.shape} | Rostro: {rostro_activo} | Muestra: {muestra_manos}      ", end="\r")

            # ---------------------------------------------------------------------
            # PRÓXIMO PASO: Aquí irá el MÓDULO 1.2 (Clasificador / Ventana Deslizante)
            # Por ahora simulamos sus salidas fijas para alimentar el Módulo 1.3
            # ---------------------------------------------------------------------
            concepto_mock = "NADA" 
            confianza_mock = 0.0
            intencion_mock = "enunciativa"
            
            # MÓDULO 1.3: Acumulación en Stack y Votación de Intención
            oracion_consolidada = consolidador_1_3.procesar_evento(
                concepto=concepto_mock,
                confianza=confianza_mock,
                intencion=intencion_mock
            )
            
            # Si el Módulo 1.3 cierra la frase, despachamos el resultado
            if oracion_consolidada:
                # MÓDULO 1.4: Aquí se llamará al sintetizador gramatical
                await websocket.send_json({
                    "texto_traducido": f"[Glosas: {oracion_consolidada['glosas']} | Modo: {oracion_consolidada['intencion_predominante']}]"
                })
                
    except WebSocketDisconnect:
        print("\n[INFO] Frontend desconectado de forma segura.")
    except Exception as e:
        print(f"\n[ERROR] Fallo crítico en el bucle del WebSocket: {e}")