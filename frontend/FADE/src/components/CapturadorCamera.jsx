import React, { useEffect, useRef, useState } from 'react';
import {
  DndContext, closestCenter, PointerSensor, useSensor, useSensors,
} from '@dnd-kit/core';
import {
  SortableContext, horizontalListSortingStrategy, arrayMove, useSortable,
} from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import { Tarjeta } from './Tarjeta';
import { TarjetaLetra } from './Tarjeta';

const API = 'http://127.0.0.1:8000';

function TarjetaSortable({ item, onToggle }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id: item.id });
  const style = { transform: CSS.Transform.toString(transform), transition, opacity: isDragging ? 0.4 : 1, touchAction: 'none' };
  return (
    <div ref={setNodeRef} style={style} {...attributes} {...listeners}>
      <Tarjeta glosa={item.glosa} tachada={item.tachada} size="sm" onClick={() => onToggle(item.id)} />
    </div>
  );
}

/*
 * Columna "Comunidad sorda" (S2N). Captura señas, arma/corrige la oración, genera
 * la voz, permite repetir el último audio y registra cada envío en el chat.
 */
export const CapturadorCamera = ({ socket, sesion, onMensaje }) => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const socketRef = useRef(null);
  const tiempoInicioRef = useRef(null);
  const cameraInstanceRef = useRef(null);

  const [status, setStatus] = useState('Iniciando servicios...');
  const [modo, setModo] = useState('capturando');
  const [conceptos, setConceptos] = useState([]);
  const [letras, setLetras] = useState([]); // deletreo en progreso
  const [deletreando, setDeletreando] = useState(false);
  const [oracion, setOracion] = useState(null);
  const [items, setItems] = useState([]);
  const [textoFinal, setTextoFinal] = useState('');

  const [dicc, setDicc] = useState([]);
  const [buscar, setBuscar] = useState('');
  const [nuevaPalabra, setNuevaPalabra] = useState('');

  // Voz (síntesis) — vive aquí porque es quien PRODUCE la voz
  const [voces, setVoces] = useState([]);
  const [voiceId, setVoiceId] = useState(sesion?.voice_id || 'Google Español');
  const [ultimaVoz, setUltimaVoz] = useState(null); // { texto, intencion }

  const modoRef = useRef(modo);
  const contadorRef = useRef(0);
  const vocesRef = useRef(voces);
  const voiceIdRef = useRef(voiceId);
  const onMensajeRef = useRef(onMensaje);
  useEffect(() => { modoRef.current = modo; }, [modo]);
  useEffect(() => { vocesRef.current = voces; }, [voces]);
  useEffect(() => { voiceIdRef.current = voiceId; }, [voiceId]);
  useEffect(() => { onMensajeRef.current = onMensaje; }, [onMensaje]);

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 8 } }));

  useEffect(() => {
    socketRef.current = socket || null;
    if (socket && tiempoInicioRef.current == null) tiempoInicioRef.current = performance.now();
  }, [socket]);

  // Cargar voces del navegador
  useEffect(() => {
    const cargar = () => setVoces(window.speechSynthesis.getVoices().filter((v) => v.lang.includes('es')));
    cargar();
    window.speechSynthesis.onvoiceschanged = cargar;
    return () => { window.speechSynthesis.onvoiceschanged = null; };
  }, []);

  const cargarDicc = () => {
    if (!sesion?.token) return;
    fetch(`${API}/diccionario`, { headers: { Authorization: `Bearer ${sesion.token}` } })
      .then((r) => r.json()).then((d) => setDicc(d.conceptos || [])).catch(() => {});
  };
  useEffect(() => { cargarDicc(); /* eslint-disable-next-line */ }, [sesion?.token]);

  const hablar = (texto, intencion, voz = voiceIdRef.current) => {
    if (!texto) return;
    const tts = window.speechSynthesis;
    tts.cancel();
    const u = new SpeechSynthesisUtterance(texto);
    u.lang = 'es-CL';
    if (intencion === 'imperativa') { u.rate = 1.25; u.pitch = 0.9; }
    else if (intencion === 'interrogativa') { u.rate = 1.05; u.pitch = 1.2; }
    else if (intencion === 'exclamativa') { u.rate = 1.2; u.pitch = 1.25; }
    else { u.rate = 1; u.pitch = 1; }
    const v = (vocesRef.current || []).find((x) => x.name === voz);
    if (v) u.voice = v;
    tts.speak(u);
  };

  useEffect(() => {
    if (!socket) return;
    const manejar = (event) => {
      let d;
      try { d = JSON.parse(event.data); } catch { return; }
      if (d.status === 'glosa_capturada') {
        if (modoRef.current === 'capturando') { setConceptos(d.stack || []); setLetras([]); }
      } else if (d.status === 'deletreo_parcial') {
        if (modoRef.current === 'capturando') setLetras(d.letras || []);
      } else if (d.status === 'modo_deletreo') {
        setDeletreando(d.activo);
      } else if (d.status === 'oracion_lista') {
        setLetras([]); setDeletreando(false);
        setOracion({ glosas: d.glosas, modalidad: d.modalidad });
        setModo('confirmando');
        setStatus('✋ Oración lista: ¿es correcta?');
      } else if (d.status === 'speak' && d.payload_audio) {
        const texto = d.payload_audio.texto;
        const intencion = d.payload_audio.intencion_aplicada || 'enunciativa';
        const glosas = d.payload_audio.glosas || [];
        setTextoFinal(texto);
        setUltimaVoz({ texto, intencion });
        setModo('reproduciendo');
        setStatus('🔊 Reproduciendo...');
        hablar(texto, intencion);
        onMensajeRef.current?.({ origen: 'sordo', glosas, texto });
      } else if (d.status === 'listo_para_capturar' || d.status === 'descartada') {
        setConceptos([]); setLetras([]); setOracion(null); setItems([]); setTextoFinal('');
        setDeletreando(false);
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

  const enviar = (obj) => { const ws = socketRef.current; if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(obj)); };
  const esCorrecto = () => {
    setModo('procesando'); setStatus('🧠 La IA está traduciendo...');
    enviar({ tipo: 'control', accion: 'confirmar', glosas_finales: oracion.glosas, modificada: false });
  };
  const descartar = () => enviar({ tipo: 'control', accion: 'descartar' });
  const grabarNueva = () => enviar({ tipo: 'control', accion: 'grabar_nuevo' });
  const repetir = () => ultimaVoz && hablar(ultimaVoz.texto, ultimaVoz.intencion);

  const cambiarVoz = (nueva) => {
    setVoiceId(nueva);
    enviar({ tipo: 'control', accion: 'seleccionar_voz', voice_id: nueva });
  };

  const iniciarCorreccion = () => {
    contadorRef.current = 0;
    setItems(oracion.glosas.map((g, i) => ({ id: `d${i}`, glosa: g, tachada: false })));
    setModo('corrigiendo');
    setStatus('✎ Corrigiendo...');
  };
  const toggleTachada = (id) => setItems((prev) => prev.map((it) => (it.id === id ? { ...it, tachada: !it.tachada } : it)));
  const agregarItem = (g) => setItems((prev) => [...prev, { id: `a${contadorRef.current++}`, glosa: g, tachada: false }]);
  const onDragEnd = ({ active, over }) => {
    if (over && active.id !== over.id) setItems((prev) => arrayMove(prev, prev.findIndex((i) => i.id === active.id), prev.findIndex((i) => i.id === over.id)));
  };
  const enviarCorreccion = () => {
    const finales = items.filter((i) => !i.tachada).map((i) => i.glosa);
    const modificada = JSON.stringify(finales) !== JSON.stringify(oracion.glosas);
    setModo('procesando'); setStatus('🧠 La IA está traduciendo...');
    enviar({ tipo: 'control', accion: 'confirmar', glosas_finales: finales, modificada });
  };
  const solicitarYAgregar = async () => {
    const g = nuevaPalabra.trim().toLowerCase();
    if (!g) return;
    try {
      await fetch(`${API}/diccionario`, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${sesion.token}` }, body: JSON.stringify({ glosa: g }) });
    } catch { /* si ya existe, la usamos */ }
    agregarItem(g); setNuevaPalabra(''); cargarDicc();
  };
  const diccFiltrado = dicc.filter((c) => c.glosa.includes(buscar.trim().toLowerCase()));

  return (
    <div className="w-full flex flex-col items-center">
      <span className="self-start text-xs font-black text-indigo-400 uppercase tracking-wider mb-2">🤟 Comunidad sorda</span>

      <div className="relative w-full aspect-video rounded-2xl border-2 border-indigo-500/30 bg-slate-900 shadow-2xl overflow-hidden">
        <video ref={videoRef} className="absolute top-0 left-0 w-full h-full object-cover scale-x-[-1]" autoPlay playsInline muted />
        <canvas ref={canvasRef} width={640} height={480} className="absolute top-0 left-0 w-full h-full object-cover scale-x-[-1] pointer-events-none" />
        <div className="absolute top-3 left-3 bg-slate-950/80 backdrop-blur-md px-3 py-1 rounded-full border border-slate-800 text-xs font-semibold z-10">{status}</div>
      </div>

      <div className="mt-4 w-full rounded-xl bg-slate-900/80 p-4 border border-slate-800 shadow-lg">
        {modo === 'capturando' && (
          <>
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-indigo-400 uppercase tracking-wider">Conceptos capturados</span>
              {!deletreando ? (
                <button onClick={() => enviar({ tipo: 'control', accion: 'iniciar_deletreo' })}
                  className="rounded-lg bg-amber-600 hover:bg-amber-500 px-3 py-1 text-xs font-bold text-white transition-colors">
                  🔤 Deletrear
                </button>
              ) : (
                <button onClick={() => enviar({ tipo: 'control', accion: 'terminar_deletreo' })}
                  className="rounded-lg bg-emerald-600 hover:bg-emerald-500 px-3 py-1 text-xs font-bold text-white transition-colors animate-pulse">
                  ✓ Terminar deletreo
                </button>
              )}
            </div>
            {deletreando && <p className="mt-1 text-[11px] text-amber-400">Deletreando… haz las letras una a una y pulsa “Terminar”.</p>}
            <div className="mt-3 flex flex-wrap items-center gap-2 min-h-[6rem]">
              {conceptos.length === 0 && letras.length === 0 && <span className="text-sm text-slate-500 self-center">Esperando señas...</span>}
              {conceptos.map((g, i) => <Tarjeta key={i} glosa={g} size="sm" />)}
              {letras.length > 0 && (
                <div className="flex items-center gap-2 rounded-xl border border-amber-400/30 bg-amber-400/5 p-2">
                  <span className="text-[9px] font-bold text-amber-400 uppercase tracking-wider">Deletreo</span>
                  {letras.map((l, i) => <TarjetaLetra key={i} letra={l} />)}
                </div>
              )}
            </div>
          </>
        )}

        {modo === 'confirmando' && oracion && (
          <>
            <span className="text-xs font-bold text-cyan-400 uppercase tracking-wider">¿Es lo que querías decir?</span>
            <div className="mt-3 flex flex-wrap gap-2">{oracion.glosas.map((g, i) => <Tarjeta key={i} glosa={g} size="sm" />)}</div>
            <div className="mt-4 grid grid-cols-3 gap-2">
              <button onClick={esCorrecto} className="rounded-lg bg-emerald-600 hover:bg-emerald-500 py-2 text-xs font-bold text-white">✓ Es correcto</button>
              <button onClick={iniciarCorreccion} className="rounded-lg bg-amber-600 hover:bg-amber-500 py-2 text-xs font-bold text-white">✎ Corregir</button>
              <button onClick={descartar} className="rounded-lg bg-slate-700 hover:bg-slate-600 py-2 text-xs font-bold text-white">✕ Descartar</button>
            </div>
          </>
        )}

        {modo === 'corrigiendo' && (
          <>
            <span className="text-xs font-bold text-amber-400 uppercase tracking-wider">Frase corregida — toca para tachar, arrastra para reordenar</span>
            <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={onDragEnd}>
              <SortableContext items={items.map((i) => i.id)} strategy={horizontalListSortingStrategy}>
                <div className="mt-3 flex flex-wrap gap-2 min-h-[5rem]">
                  {items.length === 0 && <span className="text-sm text-slate-500 self-center">Agrega palabras desde el diccionario.</span>}
                  {items.map((it) => <TarjetaSortable key={it.id} item={it} onToggle={toggleTachada} />)}
                </div>
              </SortableContext>
            </DndContext>
            <div className="mt-4 border-t border-slate-800 pt-3">
              <input value={buscar} onChange={(e) => setBuscar(e.target.value)} placeholder="Buscar en el diccionario para agregar..." className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs focus:outline-none focus:border-indigo-500/60" />
              <div className="mt-2 flex flex-wrap gap-2 max-h-40 overflow-y-auto">
                {diccFiltrado.map((c) => <Tarjeta key={c.id} glosa={c.glosa} estado={c.estado} size="sm" onClick={() => agregarItem(c.glosa)} />)}
              </div>
            </div>
            <div className="mt-3 flex gap-2">
              <input value={nuevaPalabra} onChange={(e) => setNuevaPalabra(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && solicitarYAgregar()} placeholder="¿No está? Escribe una palabra nueva" className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs focus:outline-none focus:border-indigo-500/60" />
              <button onClick={solicitarYAgregar} className="rounded-lg bg-slate-700 hover:bg-slate-600 px-3 text-xs font-bold text-white">+ Nueva</button>
            </div>
            <button onClick={enviarCorreccion} className="mt-4 w-full rounded-lg bg-indigo-600 hover:bg-indigo-500 py-2 text-sm font-bold text-white">Enviar corrección</button>
          </>
        )}

        {modo === 'procesando' && (
          <div className="flex flex-col items-center justify-center py-10 gap-3">
            <div className="flex gap-1.5">
              <span className="h-3 w-3 rounded-full bg-indigo-500 animate-bounce" style={{ animationDelay: '0ms' }} />
              <span className="h-3 w-3 rounded-full bg-indigo-500 animate-bounce" style={{ animationDelay: '150ms' }} />
              <span className="h-3 w-3 rounded-full bg-indigo-500 animate-bounce" style={{ animationDelay: '300ms' }} />
            </div>
            <p className="text-sm font-bold text-indigo-300">La IA está traduciendo tu mensaje…</p>
            <p className="text-xs text-slate-500">Espera un momento — no envíes otra seña.</p>
          </div>
        )}

        {modo === 'reproduciendo' && (
          <>
            <span className="text-xs font-bold text-cyan-400 uppercase tracking-wider">Oración enviada</span>
            <p className="mt-2 text-lg font-semibold text-slate-100">"{textoFinal}"</p>
            <div className="mt-4 grid grid-cols-2 gap-2">
              <button onClick={repetir} className="rounded-lg bg-slate-700 hover:bg-slate-600 py-2 text-xs font-bold text-white">🔊 Repetir audio</button>
              <button onClick={grabarNueva} className="rounded-lg bg-indigo-600 hover:bg-indigo-500 py-2 text-xs font-bold text-white">⟳ Grabar nueva</button>
            </div>
          </>
        )}

        {/* Selector de voz (la voz que producirá esta persona) */}
        <div className="mt-4 border-t border-slate-800 pt-3">
          <label className="text-[9px] font-bold text-slate-500 uppercase tracking-wider">Voz de salida</label>
          <select value={voiceId} onChange={(e) => cambiarVoz(e.target.value)} className="mt-1 w-full bg-slate-950 border border-slate-800 text-slate-400 rounded-lg px-2.5 py-1.5 text-xs focus:outline-none">
            {voces.map((v, i) => <option key={i} value={v.name}>{v.name}</option>)}
          </select>
        </div>
      </div>
    </div>
  );
};
