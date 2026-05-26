import React, { useState, useEffect, useRef } from 'react';

export function ModuloAudio({ socket }) {
  const [estaGrabando, setEstaGrabando] = useState(false);
  const [textoDetectado, setTextoDetectado] = useState('');
  const [voiceId, setVoiceId] = useState('Google Español'); 
  const [voces, setVoces] = useState([]);
  const [recognition, setRecognition] = useState(null);

  const [ultimaOracionBackend, setUltimaOracionBackend] = useState({
    texto: "Hola, buenos días, ¿en qué te puedo ayudar?",
    intencion: "enunciativa"
  });

  // Usamos una referencia para que el listener del WebSocket siempre tenga acceso a la voz seleccionada actual
  const voiceIdRef = useRef(voiceId);
  useEffect(() => {
    voiceIdRef.current = voiceId;
  }, [voiceId]);

  // SET DE PRUEBAS AUTOMATIZADAS (Opciones del simulador integrado)
  const opcionesSimulador = [
    { label: "❓ Pregunta (TÚ + IR + CASA)", conceptos: ["tú", "ir", "casa"], intencion: "interrogativa" },
    { label: "⚠️ Orden (SILENCIO + TÚ + ASENTAR)", conceptos: ["silencio", "tú", "asentar"], intencion: "imperativa" },
    { label: "🎉 Sorpresa (GUSTAR + VER + TÚ)", conceptos: ["gustar", "ver", "tú"], intencion: "exclamativa" },
    { label: "💬 Declaración (YO + COMER + MANZANA)", conceptos: ["yo", "comer", "manzana"], intencion: "enunciativa" }
  ];

  // Función para ejecutar la simulación enviando la ráfaga secuencial por el WS
  const ejecutarSimulacionConceptual = async (conceptos, intencion) => {
    if (!socket || socket.readyState !== WebSocket.OPEN) {
      console.error("El WebSocket está cerrado. No se puede simular.");
      return;
    }

    console.log(`\n=== INICIANDO SIMULACIÓN FRONTAL: [${intencion.toUpperCase()}] ===`);
    
    for (const concepto of conceptos) {
      console.log(`-> Simulando Seña: ${concepto.toUpperCase()}`);
      socket.send(JSON.stringify({ concepto: concepto, confianza: 0.95, intencion: intencion }));
      await new Promise(resolve => setTimeout(resolve, 300)); // Delay emulando la velocidad humana
    }

    // Cierre de la oración para obligar al Módulo 1.3 (Consolidador) a procesar
    console.log("-> Simulando: FINAL_ORACION");
    socket.send(JSON.stringify({ concepto: "FINAL_ORACION", confianza: 1.0, intencion: intencion }));
  };

  // Inicializar motores de síntesis y reconocimiento
  useEffect(() => {
    const cargarVoces = () => {
      const listaVoces = window.speechSynthesis.getVoices();
      setVoces(listaVoces.filter((v) => v.lang.includes('es')));
    };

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
        const resultadoTexto = event.results[0][0].transcript;
        setTextoDetectado(resultadoTexto);
        if (socket && socket.readyState === WebSocket.OPEN) {
          socket.send(JSON.stringify({ modo: "N2S", texto_natural: resultadoTexto }));
        }
      };
      rec.onend = () => setEstaGrabando(false);
      setRecognition(rec);
    }
  }, [socket]);

  // Escucha reactiva del WebSocket blindada contra congelamiento de referencias
  useEffect(() => {
    if (!socket) return;

    const manejarMensajeBackend = (event) => {
      try {
        const datos = JSON.parse(event.data);
        
        if (datos.status === "speak" && datos.payload_audio) {
          const nuevaFrase = datos.payload_audio.texto;
          const intencion = datos.payload_audio.intencion_aplicada || "enunciativa";
          
          console.log("[WS FRONT] Datos frescos del pipeline:", { nuevaFrase, intencion });

          setUltimaOracionBackend({ texto: nuevaFrase, intencion: intencion });
          
          // Ejecutamos pasándole dinámicamente la referencia de voz más nueva
          ejecutarSintesisVoz(nuevaFrase, intencion, voiceIdRef.current);
        }
      } catch (err) {
        console.error("Error procesando mensaje:", err);
      }
    };

    socket.addEventListener('message', manejarMensajeBackend);
    return () => socket.removeEventListener('message', manejarMensajeBackend);
  }, [socket]); // Solo depende del canal físico del socket

  const ejecutarSintesisVoz = (texto, intencion, vozActiva = voiceId) => {
    if (!texto) return;

    const sintentizador = window.speechSynthesis;
    sintentizador.cancel(); // Rompe cualquier flujo anterior inmediatamente

    const enunciado = new SpeechSynthesisUtterance(texto);
    enunciado.lang = 'es-CL';

    // Modulación según intenciones lingüísticas calculadas por el Módulo 3.0 Pasarela
    if (intencion === 'imperativa') {
      enunciado.rate = 1.25;
      enunciado.pitch = 0.9;
    } else if (intencion === 'interrogativa') {
      enunciado.rate = 1.05;
      enunciado.pitch = 1.2;
    } else if (intencion === 'exclamativa') {
      enunciado.rate = 1.20;
      enunciado.pitch = 1.25;
    } else {
      enunciado.rate = 1.0;
      enunciado.pitch = 1.0;
    }

    const vozSeleccionada = voces.find((v) => v.name === vozActiva);
    if (vozSeleccionada) enunciado.voice = vozSeleccionada;

    sintentizador.speak(enunciado);
  };

  const controlarMicrofono = () => {
    if (!recognition) return;
    estaGrabando ? recognition.stop() : recognition.start();
  };

  return (
    <div className="flex-1 flex flex-col justify-between w-full max-w-xl mx-auto gap-4">
      
      {/* SECTOR MICRÓFONO */}
      <div className="flex-1 flex flex-col items-center justify-center gap-4 py-4 bg-slate-900/10 rounded-2xl border border-slate-800/40 p-4">
        <button
          onClick={controlarMicrofono}
          className={`h-24 w-24 rounded-full bg-slate-900 border-4 flex items-center justify-center shadow-lg transition-all active:scale-95 group ${
            estaGrabando ? 'border-red-500 shadow-red-500/20 animate-pulse' : 'border-cyan-500/30 hover:border-cyan-400'
          }`}
        >
          <span className="text-2xl">{estaGrabando ? '🛑' : '🎙️'}</span>
        </button>
        <p className="text-[11px] font-medium text-slate-400 text-center max-w-xs">
          {estaGrabando ? "Escuchando voz... Habla ahora" : "Presiona para hablar (Oyente -> Sordo)"}
        </p>

        {/* Perfil de Voz */}
        <div className="w-full max-w-xs flex flex-col gap-1">
          <label className="text-[9px] font-bold text-slate-500 uppercase tracking-wider">Voz del Sistema:</label>
          <select 
            value={voiceId} 
            onChange={(e) => setVoiceId(e.target.value)}
            className="w-full bg-slate-900 border border-slate-800 text-slate-400 rounded-lg px-2.5 py-1.5 text-xs focus:outline-none"
          >
            {voces.map((v, i) => <option key={i} value={v.name}>{v.name}</option>)}
          </select>
        </div>
      </div>

      {/* NUEVO: PANEL SIMULADOR INTERNO (MÓDULO 1.2 OPTIMIZADO) */}
      <div className="rounded-xl bg-slate-900/60 border border-indigo-500/20 p-4 space-y-2.5">
        <span className="text-[10px] font-bold text-indigo-400 uppercase tracking-wider block">🧪 Inyector de Señas (Simulador de Pipeline)</span>
        <div className="grid grid-cols-2 gap-2">
          {opcionesSimulador.map((opcion, index) => (
            <button
              key={index}
              onClick={() => ejecutarSimulacionConceptual(opcion.conceptos, opcion.intencion)}
              className="text-left text-xs bg-slate-950 hover:bg-indigo-950/40 border border-slate-800 hover:border-indigo-500/40 rounded-lg p-2.5 transition-colors text-slate-300 font-medium flex flex-col gap-0.5"
            >
              <span className="text-slate-100 font-bold">{opcion.label}</span>
              <span className="text-[10px] text-slate-500 font-mono">[{opcion.conceptos.join(" ➔ ")}]</span>
            </button>
          ))}
        </div>
      </div>

      {/* SECTOR INFERIOR: VISUALIZADOR Y REPLAY */}
      <div className="w-full space-y-3">
        <div className="rounded-xl bg-slate-900 p-4 border border-slate-800 flex items-center justify-between gap-4 shadow-xl">
          <div className="flex-1">
            <span className="text-[10px] font-bold text-cyan-400 uppercase tracking-wider block">Traducción de Señas (Voz de la IA):</span>
            <p className="mt-1 text-base font-semibold text-slate-100">
              "{ultimaOracionBackend.texto}"
            </p>
          </div>
          <button
            onClick={() => ejecutarSintesisVoz(ultimaOracionBackend.texto, ultimaOracionBackend.intencion)}
            className="h-11 w-11 rounded-xl bg-indigo-600 hover:bg-indigo-500 active:scale-95 text-white flex items-center justify-center transition-all shadow-md shadow-indigo-600/10 group"
            title="Volver a escuchar"
          >
            <span className="text-lg group-hover:scale-110 transition-transform">🔊</span>
          </button>
        </div>
      </div>

    </div>
  );
}