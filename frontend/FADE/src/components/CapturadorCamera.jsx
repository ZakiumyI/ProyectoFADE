import React, { useEffect, useRef, useState } from 'react';

export const CapturadorCamera = () => {
  const videoRef = useRef(null);
  const socketRef = useRef(null);
  const tiempoInicioRef = useRef(null);
  const cameraInstanceRef = useRef(null);

  const [status, setStatus] = useState('Iniciando servicios...');
  const [iaTexto, setIaTexto] = useState('Esperando señas...');

  useEffect(() => {
    // Flag crítico para evitar que callbacks asíncronos actúen si el componente se desmontó
    let isMounted = true; 
    let ws = null;

    const { Holistic, Camera } = window;
    if (!Holistic || !Camera) {
      setStatus('🔴 Error: No se encontraron los scripts de MediaPipe.');
      return;
    }

    // 1. Inicializar WebSocket de forma aislada
    try {
      console.log("[FADE] Creando conexión de red...");
      ws = new WebSocket('ws://localhost:8000/ws/senas');
      socketRef.current = ws;

      ws.onopen = () => {
        if (!isMounted) return;
        console.log("[FADE] Conectado exitosamente.");
        setStatus('🟢 Conectado al Servidor de IA');
        tiempoInicioRef.current = performance.now();
      };

      ws.onerror = () => {
        if (!isMounted) return;
        setStatus('🔴 Error de conexión con el backend');
      };

      ws.onclose = () => {
        if (!isMounted) return;
        setStatus('⚪ Conexión cerrada');
      };

      ws.onmessage = (event) => {
        if (!isMounted) return;
        const respuesta = JSON.parse(event.data);
        if (respuesta.texto_traducido) {
          setIaTexto(respuesta.texto_traducido);
        }
      };
    } catch (e) {
      console.error("Error al inicializar WebSocket", e);
    }

    // 2. Configurar MediaPipe Holistic
    const holistic = new Holistic({
      locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/holistic/${file}`,
    });

    holistic.setOptions({
      modelComplexity: 1,
      smoothLandmarks: true,
      refineFaceLandmarks: false
    });

    holistic.onResults((results) => {
      // Validar que el componente siga vivo y el socket esté abierto
      if (!isMounted) return;
      if (!socketRef.current || socketRef.current.readyState !== WebSocket.OPEN) return;

      const tiempoRelativo = performance.now() - tiempoInicioRef.current;
      const vectorLandmarks = [];

      // Mano Izquierda (21 * 3 = 63)
      if (results.leftHandLandmarks) {
        results.leftHandLandmarks.forEach(p => vectorLandmarks.push(p.x, p.y, p.z));
      } else {
        vectorLandmarks.push(...new Array(63).fill(0));
      }

      // Mano Derecha (21 * 3 = 63)
      if (results.rightHandLandmarks) {
        results.rightHandLandmarks.forEach(p => vectorLandmarks.push(p.x, p.y, p.z));
      } else {
        vectorLandmarks.push(...new Array(63).fill(0));
      }

      // Pose Cuerpo (33 * 3 = 99)
      if (results.poseLandmarks) {
        results.poseLandmarks.forEach(p => vectorLandmarks.push(p.x, p.y, p.z));
      } else {
        vectorLandmarks.push(...new Array(99).fill(0));
      }

      const paquete = {
        timestamp: tiempoRelativo,
        data: vectorLandmarks
      };

      if (socketRef.current.readyState === WebSocket.OPEN) {
        socketRef.current.send(JSON.stringify(paquete));
      }
    });

    // 3. Inicializar Cámara de forma segura
    if (videoRef.current) {
      const camera = new Camera(videoRef.current, {
        onFrame: async () => {
          if (isMounted) {
            await holistic.send({ image: videoRef.current });
          }
        },
        width: 640,
        height: 480
      });

      cameraInstanceRef.current = camera;
      
      camera.start()
        .then(() => {
          if (isMounted) console.log("[FADE] Cámara encendida.");
        })
        .catch(err => console.error("Error al iniciar cámara:", err));
    }

    // 4. Limpieza estricta al desmontar
    return () => {
      console.log("[FADE] Limpiando procesos del componente...");
      isMounted = false;

      // Desvincular eventos del socket inmediatamente
      if (ws) {
        ws.onopen = null;
        ws.onerror = null;
        ws.onclose = null;
        ws.onmessage = null;
        if (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING) {
          ws.close();
        }
      }
      
      // Detener la cámara si existe
      if (cameraInstanceRef.current) {
        cameraInstanceRef.current.stop();
      }
    };
  }, []);

  return (
    <div className="w-full flex flex-col items-center">
      <div className="relative w-full max-w-xl aspect-video rounded-2xl border-2 border-indigo-500/30 bg-slate-900 shadow-2xl overflow-hidden flex items-center justify-center">
        <video 
          ref={videoRef} 
          className="w-full h-full object-cover scale-x-[-1]" 
          autoPlay 
          playsInline 
          muted 
        />
        <div className="absolute top-3 left-3 bg-slate-950/80 backdrop-blur-md px-3 py-1 rounded-full border border-slate-800 text-xs font-semibold">
          {status}
        </div>
      </div>

      <div className="mt-6 w-full max-w-xl rounded-xl bg-slate-900/80 p-4 border border-slate-800 shadow-lg">
        <span className="text-xs font-bold text-indigo-400 uppercase tracking-wider">Traducción de Señas:</span>
        <p className="mt-2 text-lg font-semibold text-slate-200">
          {iaTexto}
        </p>
      </div>
    </div>
  );
};