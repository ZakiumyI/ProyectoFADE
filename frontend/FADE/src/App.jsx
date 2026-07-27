import React, { useState, useEffect, useRef } from 'react';
import { Login } from './components/Login';
import { PoliticaAcuerdo } from './components/PoliticaAcuerdo';
import { Perfil } from './components/Perfil';
import { CapturadorCamera } from './components/CapturadorCamera';
import { ModuloAudio } from './components/ModuloAudio';
import { Diccionario } from './components/Diccionario';
import { Historial } from './components/Historial';

const WS_BASE = 'ws://127.0.0.1:8000/ws/senas';

function cargarSesion() {
  try {
    const raw = localStorage.getItem('fade_sesion');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function cargarChat() {
  try {
    const raw = sessionStorage.getItem('fade_chat');
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

// ¿Falta que el usuario acepte la política vigente?
function necesitaConsentimiento(s) {
  if (!s) return false;
  return !s.acepto_terminos || s.politica_aceptada !== s.politica_vigente;
}

function faseInicial(s) {
  if (!s) return 'login';
  return necesitaConsentimiento(s) ? 'politica' : 'perfil';
}

function App() {
  const [sesion, setSesion] = useState(cargarSesion);            // { token, email, voice_id, ...consent } | null
  const [fase, setFase] = useState(() => faseInicial(cargarSesion())); // 'login'|'politica'|'perfil'|'sala'
  const [socket, setSocket] = useState(null);
  const [conectado, setConectado] = useState(false);
  const [pantallaMovil, setPantallaMovil] = useState('camara'); // 'camara'|'chat'|'voz'
  const [vista, setVista] = useState('sala'); // 'sala' | 'diccionario'
  const [mensajes, setMensajes] = useState(cargarChat); // historial de la sesión
  const socketRef = useRef(null);

  // Persistir el chat en sessionStorage: sobrevive un F5, se borra al cerrar la pestaña
  useEffect(() => {
    try { sessionStorage.setItem('fade_chat', JSON.stringify(mensajes)); } catch { /* noop */ }
  }, [mensajes]);

  const agregarMensaje = (m) =>
    setMensajes((prev) => [...prev, { ...m, id: `${Date.now()}-${Math.random()}`, ts: Date.now() }]);

  const onAutenticado = (datos) => {
    localStorage.setItem('fade_sesion', JSON.stringify(datos));
    setSesion(datos);
    setFase(necesitaConsentimiento(datos) ? 'politica' : 'perfil');
  };

  const onAceptado = (consentimiento) => {
    const nueva = { ...sesion, ...consentimiento };
    localStorage.setItem('fade_sesion', JSON.stringify(nueva));
    setSesion(nueva);
    setFase('perfil');
  };

  const onEntrar = (voiceId) => {
    const nueva = { ...sesion, voice_id: voiceId };
    localStorage.setItem('fade_sesion', JSON.stringify(nueva));
    setSesion(nueva);
    setFase('sala');
  };

  const cerrarSesion = () => {
    localStorage.removeItem('fade_sesion');
    if (socketRef.current) socketRef.current.close();
    socketRef.current = null;
    setSocket(null);
    setConectado(false);
    setSesion(null);
    setFase('login');
  };

  // El WebSocket se abre SOLO al entrar a la sala, con el token en la query.
  useEffect(() => {
    if (fase !== 'sala' || !sesion?.token) return;

    const ws = new WebSocket(`${WS_BASE}?token=${encodeURIComponent(sesion.token)}`);
    socketRef.current = ws;
    setSocket(ws);

    ws.onopen = () => setConectado(true);
    ws.onerror = (e) => console.error('[WS] Error en el canal:', e);
    ws.onclose = (e) => {
      setConectado(false);
      // 1008 = el backend rechazó el token (expirado/ inválido) -> volver al login
      if (e.code === 1008) cerrarSesion();
    };

    return () => {
      ws.onopen = ws.onerror = ws.onclose = ws.onmessage = null;
      ws.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fase, sesion?.token]);

  if (fase === 'login') return <Login onAutenticado={onAutenticado} />;
  if (fase === 'politica')
    return <PoliticaAcuerdo sesion={sesion} onAceptado={onAceptado} onCerrarSesion={cerrarSesion} />;
  if (fase === 'perfil')
    return <Perfil sesion={sesion} onEntrar={onEntrar} onCerrarSesion={cerrarSesion} />;

  // fase === 'sala'
  return (
    <div className="flex h-screen flex-col overflow-hidden bg-slate-950 font-sans text-slate-100">
      <header className="flex items-center justify-between border-b border-slate-800 bg-slate-900/50 px-6 py-4 backdrop-blur-md">
        <div className="flex items-center gap-3">
          <div className={`h-3 w-3 rounded-full ${conectado ? 'bg-emerald-500 animate-pulse' : 'bg-red-500'}`} />
          <h1 className="text-xl font-black tracking-wider bg-gradient-to-r from-indigo-400 to-cyan-400 bg-clip-text text-transparent">
            Proyecto FADE
          </h1>
        </div>
        <div className="flex items-center gap-3">
          {/* Tabs Sala / Diccionario */}
          <div className="hidden md:flex gap-1 mr-2">
            <button
              onClick={() => setVista('sala')}
              className={`rounded-lg px-3 py-1 text-xs font-bold transition-colors ${vista === 'sala' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:bg-slate-800'}`}
            >
              Sala
            </button>
            <button
              onClick={() => setVista('diccionario')}
              className={`rounded-lg px-3 py-1 text-xs font-bold transition-colors ${vista === 'diccionario' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:bg-slate-800'}`}
            >
              Diccionario
            </button>
          </div>
          <span className="hidden sm:block text-xs text-slate-400">{sesion?.email}</span>
          <span className={`rounded-full px-3 py-1 text-xs font-semibold border ${
            conectado
              ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
              : 'bg-red-500/10 text-red-400 border-red-500/20'
          }`}>
            {conectado ? '● En Línea' : '○ Desconectado'}
          </span>
          <button
            onClick={cerrarSesion}
            className="rounded-lg border border-slate-800 px-3 py-1 text-xs text-slate-400 hover:text-red-400 hover:border-red-500/40 transition-colors"
          >
            Salir
          </button>
        </div>
      </header>

      {/* Tabs en móvil: Sala / Diccionario */}
      <div className="flex border-b border-slate-800 bg-slate-900 md:hidden">
        <button
          onClick={() => setVista('sala')}
          className={`flex-1 py-3 text-center text-sm font-bold transition-colors ${vista === 'sala' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:bg-slate-800'}`}
        >
          Sala
        </button>
        <button
          onClick={() => setVista('diccionario')}
          className={`flex-1 py-3 text-center text-sm font-bold transition-colors ${vista === 'diccionario' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:bg-slate-800'}`}
        >
          Diccionario
        </button>
      </div>

      {vista === 'diccionario' ? (
        <main className="flex-1 p-6 overflow-y-auto">
          <Diccionario sesion={sesion} />
        </main>
      ) : (
        <>
          {/* SELECTOR MÓVIL DE 3 VÍAS (dentro de la sala) */}
          <div className="flex border-b border-slate-800 bg-slate-900 lg:hidden">
            <button onClick={() => setPantallaMovil('camara')} className={`flex-1 py-2 text-center text-xs font-bold transition-colors ${pantallaMovil === 'camara' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:bg-slate-800'}`}>🤟 Sorda</button>
            <button onClick={() => setPantallaMovil('chat')} className={`flex-1 py-2 text-center text-xs font-bold transition-colors ${pantallaMovil === 'chat' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:bg-slate-800'}`}>💬 Chat</button>
            <button onClick={() => setPantallaMovil('voz')} className={`flex-1 py-2 text-center text-xs font-bold transition-colors ${pantallaMovil === 'voz' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:bg-slate-800'}`}>🎙️ Oyente</button>
          </div>

          <main className="flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-3 divide-y lg:divide-y-0 lg:divide-x divide-slate-800 overflow-hidden">
            <section className={`p-6 overflow-y-auto flex-col items-center ${pantallaMovil === 'camara' ? 'flex' : 'hidden lg:flex'}`}>
              <CapturadorCamera socket={socket} sesion={sesion} onMensaje={agregarMensaje} />
            </section>

            <section className={`p-6 min-h-0 bg-slate-900/30 flex-col ${pantallaMovil === 'chat' ? 'flex' : 'hidden lg:flex'}`}>
              <Historial mensajes={mensajes} />
            </section>

            <section className={`p-6 overflow-y-auto bg-slate-900/20 flex-col ${pantallaMovil === 'voz' ? 'flex' : 'hidden lg:flex'}`}>
              <ModuloAudio socket={socket} onMensaje={agregarMensaje} />
            </section>
          </main>
        </>
      )}
    </div>
  );
}

export default App;
