import React, { useState, useEffect, useRef } from 'react';
import { Tarjeta } from './Tarjeta';

/*
 * Columna "Personas oyentes" (N2S). El oyente habla; se muestra en tiempo real
 * lo que dice, se puede cancelar para regrabar, y al terminar se envía al backend
 * que devuelve las glosas LSCh. Cada captura exitosa se registra en el chat.
 */
export function ModuloAudio({ socket, onMensaje }) {
  const [estaGrabando, setEstaGrabando] = useState(false);
  const [transcripcion, setTranscripcion] = useState('');
  const [recognition, setRecognition] = useState(null);
  const [soportado, setSoportado] = useState(true);
  const [ultimaLSCh, setUltimaLSCh] = useState(null); // { texto, glosas }

  const ultimoTextoRef = useRef('');
  const cancelandoRef = useRef(false);
  const onMensajeRef = useRef(onMensaje);
  useEffect(() => { onMensajeRef.current = onMensaje; }, [onMensaje]);

  useEffect(() => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) { setSoportado(false); return; }
    const rec = new SR();
    rec.continuous = false;
    rec.interimResults = true;   // para ver el texto en tiempo real
    rec.lang = 'es-CL';
    rec.onstart = () => { setEstaGrabando(true); setTranscripcion(''); };
    rec.onresult = (event) => {
      let texto = '';
      for (let i = 0; i < event.results.length; i++) texto += event.results[i][0].transcript;
      setTranscripcion(texto);
      const ultima = event.results[event.results.length - 1];
      if (ultima.isFinal) {
        ultimoTextoRef.current = texto.trim();
        if (!cancelandoRef.current && ultimoTextoRef.current && socket && socket.readyState === WebSocket.OPEN) {
          socket.send(JSON.stringify({ modo: 'N2S', texto_natural: ultimoTextoRef.current }));
        }
      }
    };
    rec.onend = () => setEstaGrabando(false);
    setRecognition(rec);
  }, [socket]);

  // Escuchar la respuesta N2S (glosas) y registrar en el chat
  useEffect(() => {
    if (!socket) return;
    const manejar = (event) => {
      let d;
      try { d = JSON.parse(event.data); } catch { return; }
      if (d.status === 'translated' && d.modo === 'N2S') {
        const glosas = (d.glosas_resultado || []).map((g) => g.toLowerCase());
        onMensajeRef.current?.({ origen: 'oyente', glosas, texto: ultimoTextoRef.current });
        setUltimaLSCh({ texto: ultimoTextoRef.current, glosas });
        setTranscripcion('');
      }
    };
    socket.addEventListener('message', manejar);
    return () => socket.removeEventListener('message', manejar);
  }, [socket]);

  const alternarMicrofono = () => {
    if (!recognition) return;
    cancelandoRef.current = false;
    estaGrabando ? recognition.stop() : recognition.start();
  };

  const cancelar = () => {
    if (!recognition) return;
    cancelandoRef.current = true;   // evita que el resultado final se envíe
    try { recognition.abort(); } catch { /* noop */ }
    setTranscripcion('');
    setEstaGrabando(false);
  };

  return (
    <div className="flex-1 flex flex-col w-full gap-4">
      <span className="text-xs font-black text-cyan-400 uppercase tracking-wider">🎙️ Personas oyentes</span>

      <div className="flex-1 flex flex-col items-center justify-center gap-5 py-6 bg-slate-900/20 rounded-2xl border border-slate-800/50 p-4">
        {!soportado && (
          <p className="text-xs text-red-400 text-center">Tu navegador no soporta reconocimiento de voz.<br />Usa Google Chrome.</p>
        )}

        <button
          onClick={alternarMicrofono}
          disabled={!soportado}
          className={`h-28 w-28 rounded-full bg-slate-900 border-4 flex items-center justify-center shadow-lg transition-all active:scale-95 disabled:opacity-40 ${
            estaGrabando ? 'border-red-500 shadow-red-500/20 animate-pulse' : 'border-cyan-500/30 hover:border-cyan-400'
          }`}
        >
          <span className="text-3xl">{estaGrabando ? '🛑' : '🎙️'}</span>
        </button>

        <p className="text-xs font-medium text-slate-400 text-center max-w-xs">
          {estaGrabando ? 'Escuchando... habla ahora' : 'Presiona y habla. Al terminar se traduce a señas.'}
        </p>

        {/* Transcripción en vivo */}
        <div className="w-full min-h-[4rem] rounded-xl bg-slate-950 border border-slate-800 p-3">
          <span className="text-[9px] font-bold text-slate-500 uppercase tracking-wider">En tiempo real</span>
          <p className="mt-1 text-sm text-slate-200">{transcripcion || <span className="text-slate-600">…</span>}</p>
        </div>

        {(estaGrabando || transcripcion) && (
          <button onClick={cancelar} className="rounded-lg border border-slate-700 px-4 py-1.5 text-xs font-bold text-slate-300 hover:text-red-400 hover:border-red-500/40 transition-colors">
            ✕ Cancelar y regrabar
          </button>
        )}
      </div>

      {/* Última frase dicha, en forma LSCh (para que la lea la persona sorda) */}
      {ultimaLSCh && (
        <div className="rounded-2xl bg-cyan-500/5 border-2 border-cyan-500/30 p-4">
          <span className="text-[10px] font-bold text-cyan-400 uppercase tracking-wider">Última frase en LSCh</span>
          <p className="mt-0.5 text-xs text-slate-500 italic">"{ultimaLSCh.texto}"</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {ultimaLSCh.glosas.length === 0
              ? <span className="text-sm text-slate-500">—</span>
              : ultimaLSCh.glosas.map((g, i) => <Tarjeta key={i} glosa={g} size="sm" />)}
          </div>
        </div>
      )}
    </div>
  );
}
