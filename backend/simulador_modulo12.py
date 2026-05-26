import asyncio
import json
import websockets

async def simular_rafaga_senas():
    # CORRECCIÓN: Apuntamos exactamente a la ruta unificada de tu main.py
    uri = "ws://127.0.0.1:8000/ws/senas" 
    
    try:
        async with websockets.connect(uri) as websocket:
            print("=== SIMULADOR MÓDULO 1.2 ACTIVO ===")
            print(f"Conectado exitosamente a {uri}. Enviando ráfaga de señas...")

            # 1. Seña TÚ
            print("-> Enviando: TÚ")
            await websocket.send(json.dumps({"concepto": "tú", "confianza": 0.95, "intencion": "interrogativa"}))
            await asyncio.sleep(0.4) 

            # 2. Seña IR
            print("-> Enviando: IR")
            await websocket.send(json.dumps({"concepto": "ir", "confianza": 0.91, "intencion": "interrogativa"}))
            await asyncio.sleep(0.4)

            # 3. Seña CASA
            print("-> Enviando: CASA")
            await websocket.send(json.dumps({"concepto": "casa", "confianza": 0.94, "intencion": "interrogativa"}))
            await asyncio.sleep(0.4)

            # 4. Fin de la Oración
            print("-> Enviando: FINAL_ORACION")
            await websocket.send(json.dumps({"concepto": "FINAL_ORACION", "confianza": 1.0, "intencion": "interrogativa"}))
            
            print("Esperando procesamiento del pipeline del backend...")
            respuesta = await websocket.recv()
            print(f"\n[ÉXITO - JSON RECIBIDO]:\n{respuesta}")
            
    except Exception as e:
        print(f"\n[ERROR DE CONEXIÓN]: No se pudo procesar el test. Detalles: {e}")

if __name__ == "__main__":
    asyncio.run(simular_rafaga_senas())