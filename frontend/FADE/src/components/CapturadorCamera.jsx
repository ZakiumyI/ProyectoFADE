import React, { useEffect, useRef, useState } from 'react';

export const CapturadorCamera = () => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null); // Ref para el lienzo de dibujo
  const socketRef = useRef(null);
  const tiempoInicioRef = useRef(null);
  const cameraInstanceRef = useRef(null);

  const [status, setStatus] = useState('Iniciando servicios...');
  const [iaTexto, setIaTexto] = useState('Esperando señas...');

  useEffect(() => {
    let isMounted = true; 
    let ws = null;

    const { Holistic, Camera, drawConnectors, drawLandmarks } = window;
    
    // Validar que todas las utilidades de MediaPipe estén cargadas
    if (!Holistic || !Camera || !drawConnectors || !drawLandmarks) {
      setStatus('🔴 Error: Scripts de MediaPipe o Drawing_Utils no encontrados.');
      return;
    }

    // 1. Inicializar WebSocket
    try {
      ws = new WebSocket('ws://localhost:8000/ws/senas');
      socketRef.current = ws;

      ws.onopen = () => {
        if (!isMounted) return;
        setStatus('🟢 Conectado al Servidor de IA (Malla Completa)');
        tiempoInicioRef.current = performance.now();
      };
      ws.onerror = () => isMounted && setStatus('🔴 Error de comunicación');
      ws.onclose = () => isMounted && setStatus('⚪ Conexión cerrada');
      ws.onmessage = (event) => {
        if (!isMounted) return;
        const respuesta = JSON.parse(event.data);
        if (respuesta.texto_traducido) setIaTexto(respuesta.texto_traducido);
      };
    } catch (e) {
      console.error(e);
    }

    // 2. Configurar Holistic habilitando la geometría refinada del rostro
    const holistic = new Holistic({
      locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/holistic/${file}`,
    });

    holistic.setOptions({
      modelComplexity: 1,
      smoothLandmarks: true,
      refineFaceLandmarks: true // Habilita detalles de ojos e iris si fuesen necesarios
    });

    // 3. Procesar resultados y DIBUJAR
    holistic.onResults((results) => {
      if (!isMounted) return;

      // --- SECCIÓN DE DIBUJO ---
      const canvasCtx = canvasRef.current?.getContext('2d');
      if (canvasCtx && canvasRef.current) {
        // Limpiar el lienzo anterior
        canvasCtx.clearRect(0, 0, canvasRef.current.width, canvasRef.current.height);
        
        // A. Dibujar Malla Facial (Face Mesh) en gris translúcido
        if (results.faceLandmarks) {
          drawConnectors(canvasCtx, results.faceLandmarks, window.FACEMESH_TESSELATION,
            { color: '#C0C0C040', lineWidth: 1 });
        }

        // B. Dibujar las conexiones del cuerpo (Pose) en Rojo
        if (results.poseLandmarks) {
          drawConnectors(canvasCtx, results.poseLandmarks, window.POSE_CONNECTIONS,
            { color: '#FF0000', lineWidth: 2 });
          drawLandmarks(canvasCtx, results.poseLandmarks,
            { color: '#FF0000', lineWidth: 1, radius: 2 });
        }
        
        // C. Dibujar Mano Izquierda en Azul
        if (results.leftHandLandmarks) {
          drawConnectors(canvasCtx, results.leftHandLandmarks, window.HAND_CONNECTIONS,
            { color: '#0000FF', lineWidth: 2 });
          drawLandmarks(canvasCtx, results.leftHandLandmarks,
            { color: '#0000FF', lineWidth: 1, radius: 2 });
        }
        
        // D. Dibujar Mano Derecha en Verde
        if (results.rightHandLandmarks) {
          drawConnectors(canvasCtx, results.rightHandLandmarks, window.HAND_CONNECTIONS,
            { color: '#00FF00', lineWidth: 2 });
          drawLandmarks(canvasCtx, results.rightHandLandmarks,
            { color: '#00FF00', lineWidth: 1, radius: 2 });
        }
      }
      // -------------------------

      // Enviar datos al Backend si el socket está listo
      if (!socketRef.current || socketRef.current.readyState !== WebSocket.OPEN) return;

      const tiempoRelativo = performance.now() - tiempoInicioRef.current;
      const vectorLandmarks = [];

      // Mano Izquierda (21 puntos * 3 = 63 floats)
      if (results.leftHandLandmarks) {
        results.leftHandLandmarks.forEach(p => vectorLandmarks.push(p.x, p.y, p.z));
      } else {
        vectorLandmarks.push(...new Array(63).fill(0));
      }

      // Mano Derecha (21 puntos * 3 = 63 floats)
      if (results.rightHandLandmarks) {
        results.rightHandLandmarks.forEach(p => vectorLandmarks.push(p.x, p.y, p.z));
      } else {
        vectorLandmarks.push(...new Array(63).fill(0));
      }

      // Pose Torso (33 puntos * 3 = 99 floats)
      if (results.poseLandmarks) {
        results.poseLandmarks.forEach(p => vectorLandmarks.push(p.x, p.y, p.z));
      } else {
        vectorLandmarks.push(...new Array(99).fill(0));
      }

      // Rostro / Face Mesh Completo (468 puntos * 3 = 1404 floats)
      if (results.faceLandmarks) {
        // Limitamos estrictamente a los primeros 468 puntos base si activa el iris
        const puntosBase = results.faceLandmarks.slice(0, 468);
        puntosBase.forEach(p => vectorLandmarks.push(p.x, p.y, p.z));
        
        // Si por alguna razón intercepta menos puntos de la malla base, rellenamos la diferencia
        if (puntosBase.length < 468) {
          const faltantes = 468 - puntosBase.length;
          vectorLandmarks.push(...new Array(faltantes * 3).fill(0));
        }
      } else {
        vectorLandmarks.push(...new Array(1404).fill(0));
      }

      // Despachar el vector de dimensiones consolidadas (1629 floats)
      socketRef.current.send(JSON.stringify({ timestamp: tiempoRelativo, data: vectorLandmarks }));
    });

    // 4. Encender Cámara
    if (videoRef.current) {
      const camera = new Camera(videoRef.current, {
        onFrame: async () => {
          if (isMounted) await holistic.send({ image: videoRef.current });
        },
        width: 640,
        height: 480
      });
      cameraInstanceRef.current = camera;
      camera.start();
    }

    return () => {
      isMounted = false;
      if (ws) {
        ws.onopen = null; ws.onerror = null; ws.onclose = null; ws.onmessage = null;
        if (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING) ws.close();
      }
      if (cameraInstanceRef.current) cameraInstanceRef.current.stop();
    };
  }, []);

  return (
    <div className="w-full flex flex-col items-center">
      <div className="relative w-full max-w-xl aspect-video rounded-2xl border-2 border-indigo-500/30 bg-slate-900 shadow-2xl overflow-hidden">
        {/* Capa 1: El Video */}
        <video 
          ref={videoRef} 
          className="absolute top-0 left-0 w-full h-full object-cover scale-x-[-1]" 
          autoPlay 
          playsInline 
          muted 
        />

        {/* Capa 2: El Canvas de dibujo */}
        <canvas 
          ref={canvasRef}
          width={640}
          height={480}
          className="absolute top-0 left-0 w-full h-full object-cover scale-x-[-1] pointer-events-none"
        />

        {/* Capa 3: Badge de Estado */}
        <div className="absolute top-3 left-3 bg-slate-950/80 backdrop-blur-md px-3 py-1 rounded-full border border-slate-800 text-xs font-semibold z-10">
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