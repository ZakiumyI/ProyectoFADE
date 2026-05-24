from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import json
import numpy as np

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "Servidor FADE activo"}

@app.websocket("/ws/senas")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("\n[INFO] ¡Frontend conectado!")
    try:
        while True:
            data = await websocket.receive_text()
            paquete = json.loads(data)
            timestamp = paquete.get("timestamp", 0.0)
            landmarks = paquete.get("data", [])
            vector_np = np.array(landmarks, dtype=np.float32)
            
            if vector_np.shape[0] == 225:
                print(f"[Frame] Tiempo: {timestamp:0.2f}ms | Vector: {vector_np.shape}", end="\r")
    except WebSocketDisconnect:
        print("\n[INFO] Frontend desconectado.")