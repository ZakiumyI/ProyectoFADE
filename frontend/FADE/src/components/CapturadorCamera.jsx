import React, { useEffect, useRef, useState } from 'react';
import {
  DndContext, closestCenter, PointerSensor, useSensor, useSensors,
} from '@dnd-kit/core';
import {
  SortableContext, horizontalListSortingStrategy, arrayMove, useSortable,
} from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import { Tarjeta } from './Tarjeta';

const API = 'http://127.0.0.1:8000';

// Tarjeta arrastrable y tachable dentro de la frase corregida
function TarjetaSortable({ item, onToggle }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id: item.id });
  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.4 : 1,
    touchAction: 'none', // necesario para arrastrar en tablet
  };
  return (
    <div ref={setNodeRef} style={style} {...attributes} {...listeners}>
      <Tarjeta glosa={item.glosa} tachada={item.tachada} size="sm" onClick={() => onToggle(item.id)} />
    </div>
  );
}

/*
 * capturando   -> tarjetas en vivo
 * confirmando  -> ¿correcta? correcta / corregir / descartar
 * corrigiendo  -> tachar tocando, arrastrar para reordenar, agregar del diccionario o nueva
 * reproduciendo-> resultado + grabar otra
 */
export const CapturadorCamera = ({ socket, sesion }) => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const socketRef = useRef(null);
  const tiempoInicioRef = useRef(null);
  const cameraInstanceRef = useRef(null);

  const [status, setStatus] = useState('Iniciando servicios...');
  const [modo, setModo] = useState('capturando');
  const [conceptos, setConceptos] = useState([]);
  const [oracion, setOracion] = useState(null);     // { glosas, modalidad }
  const [items, setItems] = useState([]);            // [{ id, glosa, tachada }]
  const [textoFinal, setTextoFinal] = useState('');

  const [dicc, setDicc] = useState([]);
  const [buscar, setBuscar] = useState('');
  const [nuevaPalabra, setNuevaPalabra] = useState('');

  const modoRef = useRef(modo);
  const contadorRef = useRef(0);
  useEffect(() => { modoRef.current = modo; }, [modo]);

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 8 } }));

  useEffect(() => {
    socketRef.current = socket || null;
    if (socket && tiempoInicioRef.current == null) tiempoInicioRef.current = performance.now();
  }, [socket]);

  const cargarDicc = () => {
    if (!sesion?.token) return;
    fetch(`${API}/diccionario`, { headers: { Authorization: `Bearer ${sesion.token}` } })
      .then((r) => r.json()).then((d) => setDicc(d.conceptos || [])).catch(() => {});
  };
  useEffect(() => { cargarDicc(); /* eslint-disable-next-line */ }, [sesion?.token]);

  useEffect(() => {
    if (!socket) return;
    const manejar = (event) => {
      let d;
      try { d = JSON.parse(event.data); } catch { return; }
      if (d.status === 'glosa_capturada') {
        if (modoRef.current === 'capturando') setConceptos(d.stack || []);
      } else if (d.status === 'oracion_lista') {
        setOracion({ glosas: d.glosas, modalidad: d.modalidad });
        setModo('confirmando');
        setStatus('✋ Oración lista: ¿es correcta?');
      } else if (d.status === 'speak' && d.payload_audio) {
        setTextoFinal(d.payload_audio.texto);
        setModo('reproduciendo');
        setStatus('🔊 Reproduciendo...');
      } else if (d.status === 'listo_para_capturar' || d.status === 'descartada') {
        setConceptos([]); setOracion(null); setItems([]); setTextoFinal('');
        setModo('capturando');
        setStatus('🟢 Capturando señas...');
      }
    };
    socket.addEventListener('message', manejar);
    return () => socket.removeEventListener('message', manejar);
  }, [socket]);

  useEffect(() => {
    let isMounted = true;
    const { Holistic, Camera, drawConnectors, drawLandmarks } = window;
    if (!Holistic || !Camera || !drawConnectors || !drawLandmarks) {
      setStatus('🔴 Error: scripts de MediaPipe no encontrados.');
      return;
    }
    const holistic = new Holistic({ locateFile: (f) => `https://cdn.jsdelivr.net/npm/@mediapipe/holistic/${f}` });
    holistic.setOptions({ modelComplexity: 1, smoothLandmarks: true, refineFaceLandmarks: true });

    holistic.onResults((results) => {
      if (!isMounted) return;
      const ctx = canvasRef.current?.getContext('2d');
      if (ctx && canvasRef.current) {
        ctx.clearRect(0, 0, canvasRef.current.width, canvasRef.current.height);
        if (results.faceLandmarks) drawConnectors(ctx, results.faceLandmarks, window.FACEMESH_TESSELATION, { color: '#C0C0C040', lineWidth: 1 });
        if (results.poseLandmarks) { drawConnectors(ctx, results.poseLandmarks, window.POSE_CONNECTIONS, { color: '#FF0000', lineWidth: 2 }); drawLandmarks(ctx, results.poseLandmarks, { color: '#FF0000', lineWidth: 1, radius: 2 }); }
        if (results.leftHandLandmarks) { drawConnectors(ctx, results.leftHandLandmarks, window.HAND_CONNECTIONS, { color: '#0000FF', lineWidth: 2 }); drawLandmarks(ctx, results.leftHandLandmarks, { color: '#0000FF', lineWidth: 1, radius: 2 }); }
        if (results.rightHandLandmarks) { drawConnectors(ctx, results.rightHandLandmarks, window.HAND_CONNECTIONS, { color: '#00FF00', lineWidth: 2 }); drawLandmarks(ctx, results.rightHandLandmarks, { color: '#00FF00', lineWidth: 1, radius: 2 }); }
      }

      const ws = socketRef.current;
      if (!ws || ws.readyState !== WebSocket.OPEN) return;
      if (modoRef.current === 'capturando' && (status.startsWith('Iniciando') || status.startsWith('🔴'))) setStatus('🟢 Capturando señas...');

      const v = [];
      if (results.leftHandLandmarks) results.leftHandLandmarks.forEach((p) => v.push(p.x, p.y, p.z)); else v.push(...new Array(63).fill(0));
      if (results.rightHandLandmarks) results.rightHandLandmarks.forEach((p) => v.push(p.x, p.y, p.z)); else v.push(...new Array(63).fill(0));
      if (results.poseLandmarks) results.poseLandmarks.forEach((p) => v.push(p.x, p.y, p.z)); else v.push(...new Array(99).fill(0));
      if (results.faceLandmarks) {
        const base = results.faceLandmarks.slice(0, 468);
        base.forEach((p) => v.push(p.x, p.y, p.z));
        if (base.length < 468) v.push(...new Array((468 - base.length) * 3).fill(0));
      } else v.push(...new Array(1404).fill(0));

      const ts = performance.now() - (tiempoInicioRef.current ?? performance.now());
      ws.send(JSON.stringify({ timestamp: ts, data: v }));
    });

    if (videoRef.current) {
      const camera = new Camera(videoRef.current, {
        onFrame: async () => { if (isMounted) await holistic.send({ image: videoRef.current }); },
        width: 640, height: 480,
      });
      cameraInstanceRef.current = camera;
      camera.start();
    }
    return () => { isMounted = false; if (cameraInstanceRef.current) cameraInstanceRef.current.stop(); };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // ---- acciones ----
  const enviar = (obj) => { const ws = socketRef.current; if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(obj)); };

  const esCorrecto = () => enviar({ tipo: 'control', accion: 'confirmar', glosas_finales: oracion.glosas, modificada: false });
  const descartar = () => enviar({ tipo: 'control', accion: 'descartar' });
  const grabarNueva = () => enviar({ tipo: 'control', accion: 'grabar_nuevo' });

  const iniciarCorreccion = () => {
    contadorRef.current = 0;
    setItems(oracion.glosas.map((g, i) => ({ id: `d${i}`, glosa: g, tachada: false })));
    setModo('corrigiendo');
    setStatus('✎ Corrigiendo...');
  };

  const toggleTachada = (id) =>
    setItems((prev) => prev.map((it) => (it.id === id ? { ...it, tachada: !it.tachada } : it)));

  const agregarItem = (g) =>
    setItems((prev) => [...prev, { id: `a${contadorRef.current++}`, glosa: g, tachada: false }]);

  const onDragEnd = ({ active, over }) => {
    if (over && active.id !== over.id) {
      setItems((prev) => arrayMove(prev, prev.findIndex((i) => i.id === active.id), prev.findIndex((i) => i.id === over.id)));
    }
  };

  const enviarCorreccion = () => {
    const finales = items.filter((i) => !i.tachada).map((i) => i.glosa);
    const modificada = JSON.stringify(finales) !== JSON.stringify(oracion.glosas);
    enviar({ tipo: 'control', accion: 'confirmar', glosas_finales: finales, modificada });
  };

  const solicitarYAgregar = async () => {
    const g = nuevaPalabra.trim().toLowerCase();
    if (!g) return;
    try {
      await fetch(`${API}/diccionario`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${sesion.token}` },
        body: JSON.stringify({ glosa: g }),
      });
    } catch { /* si ya existe, la usamos igual */ }
    agregarItem(g);
    setNuevaPalabra('');
    cargarDicc();
  };

  const diccFiltrado = dicc.filter((c) => c.glosa.includes(buscar.trim().toLowerCase()));

  return (
    <div className="w-full flex flex-col items-center">
      <div className="relative w-full max-w-xl aspect-video rounded-2xl border-2 border-indigo-500/30 bg-slate-900 shadow-2xl overflow-hidden">
        <video ref={videoRef} className="absolute top-0 left-0 w-full h-full object-cover scale-x-[-1]" autoPlay playsInline muted />
        <canvas ref={canvasRef} width={640} height={480} className="absolute top-0 left-0 w-full h-full object-cover scale-x-[-1] pointer-events-none" />
        <div className="absolute top-3 left-3 bg-slate-950/80 backdrop-blur-md px-3 py-1 rounded-full border border-slate-800 text-xs font-semibold z-10">
          {status}
        </div>
      </div>

      <div className="mt-6 w-full max-w-xl rounded-xl bg-slate-900/80 p-4 border border-slate-800 shadow-lg">
        {modo === 'capturando' && (
          <>
            <span className="text-xs font-bold text-indigo-400 uppercase tracking-wider">Conceptos capturados</span>
            <div className="mt-3 flex flex-wrap gap-2 min-h-[6rem]">
              {conceptos.length === 0 && <span className="text-sm text-slate-500 self-center">Esperando señas...</span>}
              {conceptos.map((g, i) => <Tarjeta key={i} glosa={g} size="sm" />)}
            </div>
          </>
        )}

        {modo === 'confirmando' && oracion && (
          <>
            <span className="text-xs font-bold text-cyan-400 uppercase tracking-wider">¿Es lo que querías decir?</span>
            <div className="mt-3 flex flex-wrap gap-2">
              {oracion.glosas.map((g, i) => <Tarjeta key={i} glosa={g} size="sm" />)}
            </div>
            <div className="mt-4 grid grid-cols-3 gap-2">
              <button onClick={esCorrecto} className="rounded-lg bg-emerald-600 hover:bg-emerald-500 py-2 text-xs font-bold text-white transition-colors">✓ Es correcto</button>
              <button onClick={iniciarCorreccion} className="rounded-lg bg-amber-600 hover:bg-amber-500 py-2 text-xs font-bold text-white transition-colors">✎ Corregir</button>
              <button onClick={descartar} className="rounded-lg bg-slate-700 hover:bg-slate-600 py-2 text-xs font-bold text-white transition-colors">✕ Descartar</button>
            </div>
          </>
        )}

        {modo === 'corrigiendo' && (
          <>
            <span className="text-xs font-bold text-amber-400 uppercase tracking-wider">
              Frase corregida — toca para tachar, arrastra para reordenar
            </span>
            <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={onDragEnd}>
              <SortableContext items={items.map((i) => i.id)} strategy={horizontalListSortingStrategy}>
                <div className="mt-3 flex flex-wrap gap-2 min-h-[5rem]">
                  {items.length === 0 && <span className="text-sm text-slate-500 self-center">Agrega palabras desde el diccionario.</span>}
                  {items.map((it) => <TarjetaSortable key={it.id} item={it} onToggle={toggleTachada} />)}
                </div>
              </SortableContext>
            </DndContext>

            <div className="mt-4 border-t border-slate-800 pt-3">
              <input value={buscar} onChange={(e) => setBuscar(e.target.value)} placeholder="Buscar en el diccionario para agregar..."
                className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs focus:outline-none focus:border-indigo-500/60" />
              <div className="mt-2 flex flex-wrap gap-2 max-h-40 overflow-y-auto">
                {diccFiltrado.map((c) => <Tarjeta key={c.id} glosa={c.glosa} estado={c.estado} size="sm" onClick={() => agregarItem(c.glosa)} />)}
              </div>
            </div>

            <div className="mt-3 flex gap-2">
              <input value={nuevaPalabra} onChange={(e) => setNuevaPalabra(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && solicitarYAgregar()}
                placeholder="¿No está? Escribe una palabra nueva"
                className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs focus:outline-none focus:border-indigo-500/60" />
              <button onClick={solicitarYAgregar} className="rounded-lg bg-slate-700 hover:bg-slate-600 px-3 text-xs font-bold text-white">+ Nueva</button>
            </div>

            <button onClick={enviarCorreccion} className="mt-4 w-full rounded-lg bg-indigo-600 hover:bg-indigo-500 py-2 text-sm font-bold text-white transition-colors">
              Enviar corrección
            </button>
          </>
        )}

        {modo === 'reproduciendo' && (
          <>
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-cyan-400 uppercase tracking-wider">Oración enviada</span>
              <button onClick={grabarNueva} className="rounded-lg bg-indigo-600 hover:bg-indigo-500 active:scale-95 px-3 py-1 text-xs font-bold text-white transition-all">⟳ Grabar nueva</button>
            </div>
            <p className="mt-2 text-lg font-semibold text-slate-100">"{textoFinal}"</p>
          </>
        )}
      </div>
    </div>
  );
};
