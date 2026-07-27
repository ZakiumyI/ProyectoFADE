import React, { useState, useEffect, useRef } from 'react';

export function ModuloAudio({ socket, voiceIdInicial }) {
  const [estaGrabando, setEstaGrabando] = useState(false);
  const [textoDetectado, setTextoDetectado] = useState('');
  const [voiceId, setVoiceId] = useState(voiceIdInicial || 'Google Español');
  const [voces, setVoces] = useState([]);
  const [recognition, setRecognition] = useState(null);
  const [glosasLSCh, setGlosasLSCh] = useState([]); // resultado del camino Voz -> LSCh

  const [ultimaOracion, setUltimaOracion] = useState({
    texto: 'Aquí aparecerá lo que diga la persona sorda.',
    intencion: 'enunciativa',
  });

  // Refs para que los listeners del socket siempre lean el valor más reciente
  const voiceIdRef = useRef(voiceId);
  const vocesRef = useRef(voces);
  useEffect(() => { voiceIdRef.current = voiceId; }, [voiceId]);
  useEffect(() => { vocesRef.current = voces; }, [voces]);

  // Inicializar síntesis y reconocimiento de voz
  useEffect(() => {
    const cargarVoces = () => setVoces(window.speechSynthesis.getVoices().filter((v) => v.lang.includes('es')));
    cargarVoces();
    window.speechSynthesis.onvoiceschanged = cargarVoces;

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition) {
      const rec = new SpeechRecognition();
      rec.continuous = false;
      rec.interimResults = false;
      rec.lang = 'es-CL';
      rec.onstart = () => setEstaGrabando(true);
      rec.onresult = (event) => {
        const txt = event.results[0][0].transcript;
        setTextoDetectado(txt);
        if (socket && socket.readyState === WebSocket.OPEN) {
          socket.send(JSON.stringify({ modo: 'N2S', texto_natural: txt }));
        }
      };
      rec.onend = () => setEstaGrabando(false);
      setRecognition(rec);
    }
    return () => { window.speechSynthesis.onvoiceschanged = null; };
  }, [socket]);

  // Escuchar el socket compartido
  useEffect(() => {
    if (!socket) return;
    const manejar = (event) => {
      let d;
      try { d = JSON.parse(event.data); } catch { return; }

      // Camino S2N: el backend manda la voz sintetizada
      if (d.status === 'speak' && d.payload_audio) {
        const texto = d.payload_audio.texto;
        const intencion = d.payload_audio.intencion_aplicada || 'enunciativa';
        setUltimaOracion({ texto, intencion });
        ejecutarSintesisVoz(texto, intencion, voiceIdRef.current);
      }

      // Camino N2S: el backend devuelve las glosas en gramática LSCh
      if (d.status === 'translated' && d.modo === 'N2S') {
        setGlosasLSCh(d.glosas_resultado || []);
      }
    };
    socket.addEventListener('message', manejar);
    return () => socket.removeEventListener('message', manejar);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [socket]);

  const ejecutarSintesisVoz = (texto, intencion, vozActiva = voiceIdRef.current) => {
    if (!texto) return;
    const tts = window.speechSynthesis;
    tts.cancel();

    const u = new SpeechSynthesisUtterance(texto);
    u.lang = 'es-CL';
    if (intencion === 'imperativa') { u.rate = 1.25; u.pitch = 0.9; }
    else if (intencion === 'interrogativa') { u.rate = 1.05; u.pitch = 1.2; }
    else if (intencion === 'exclamativa') { u.rate = 1.2; u.pitch = 1.25; }
    else { u.rate = 1.0; u.pitch = 1.0; }

    const v = (vocesRef.current || []).find((x) => x.name === vozActiva);
    if (v) u.voice = v;
    tts.speak(u);
  };

  const cambiarVoz = (nuevaVoz) => {
    setVoiceId(nuevaVoz);
    // Persistimos la preferencia en el backend (queda para próximas sesiones)
    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ tipo: 'control', accion: 'seleccionar_voz', voice_id: nuevaVoz }));
    }
  };

  const controlarMicrofono = () => {
    if (!recognition) return;
    estaGrabando ? recognition.stop() : recognition.start();
  };

  return (
    <div className="flex-1 flex flex-col justify-between w-full max-w-xl mx-auto gap-4">
      {/* MICRÓFONO */}
      <div className="flex-1 flex flex-col items-center justify-center gap-4 py-4 bg-slate-900/10 rounded-2xl border border-slate-800/40 p-4">
        <button
          onClick={controlarMicrofono}
          className={`h-24 w-24 rounded-full bg-slate-900 border-4 flex items-center justify-center shadow-lg transition-all active:scale-95 ${
            estaGrabando ? 'border-red-500 shadow-red-500/20 animate-pulse' : 'border-cyan-500/30 hover:border-cyan-400'
          }`}
        >
          <span className="text-2xl">{estaGrabando ? '🛑' : '🎙️'}</span>
        </button>
        <p className="text-[11px] font-medium text-slate-400 text-center max-w-xs">
          {estaGrabando ? 'Escuchando... habla ahora' : 'Presiona para hablar (Oyente → Sordo)'}
        </p>

        <div className="w-full max-w-xs flex flex-col gap-1">
          <label className="text-[9px] font-bold text-slate-500 uppercase tracking-wider">Voz del sistema</label>
          <select
            value={voiceId}
            onChange={(e) => cambiarVoz(e.target.value)}
            className="w-full bg-slate-900 border border-slate-800 text-slate-400 rounded-lg px-2.5 py-1.5 text-xs focus:outline-none"
          >
            {voces.map((v, i) => <option key={i} value={v.name}>{v.name}</option>)}
          </select>
        </div>
      </div>

      {/* VOZ -> LSCh: lo que dijo el oyente, en gramática de señas */}
      <div className="rounded-xl bg-slate-900/60 border border-cyan-500/20 p-4">
        <span className="text-[10px] font-bold text-cyan-400 uppercase tracking-wider block">Traducción a LSCh (para el avatar)</span>
        {textoDetectado && <p className="mt-1 text-xs text-slate-500 italic">"{textoDetectado}"</p>}
        <div className="mt-2 flex flex-wrap gap-2 min-h-[2rem]">
          {glosasLSCh.length === 0 && <span className="text-sm text-slate-500">Habla para ver las glosas...</span>}
          {glosasLSCh.map((g, i) => (
            <span key={i} className="rounded-lg bg-cyan-500/10 border border-cyan-500/30 px-2.5 py-1 text-xs font-semibold text-cyan-300">
              {g}
            </span>
          ))}
        </div>
      </div>

      {/* ÚLTIMA ORACIÓN DE LA IA + REPLAY */}
      <div className="rounded-xl bg-slate-900 p-4 border border-slate-800 flex items-center justify-between gap-4 shadow-xl">
        <div className="flex-1">
          <span className="text-[10px] font-bold text-indigo-400 uppercase tracking-wider block">Voz de la IA (última oración)</span>
          <p className="mt-1 text-base font-semibold text-slate-100">"{ultimaOracion.texto}"</p>
        </div>
        <button
          onClick={() => ejecutarSintesisVoz(ultimaOracion.texto, ultimaOracion.intencion, voiceId)}
          className="h-11 w-11 rounded-xl bg-indigo-600 hover:bg-indigo-500 active:scale-95 text-white flex items-center justify-center transition-all shadow-md"
          title="Reproducir de nuevo"
        >
          <span className="text-lg">🔊</span>
        </button>
      </div>
    </div>
  );
}
