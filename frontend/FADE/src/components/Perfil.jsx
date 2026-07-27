import React, { useState, useEffect } from 'react';

const API = 'http://127.0.0.1:8000';

export function Perfil({ sesion, onEntrar, onCerrarSesion }) {
  const [voces, setVoces] = useState([]);
  const [voiceId, setVoiceId] = useState(sesion.voice_id || 'Google Español');
  const [guardando, setGuardando] = useState(false);

  // Cargar las voces disponibles del navegador (Web Speech API)
  useEffect(() => {
    const cargar = () => {
      const lista = window.speechSynthesis.getVoices().filter((v) => v.lang.includes('es'));
      setVoces(lista);
    };
    cargar();
    window.speechSynthesis.onvoiceschanged = cargar;
    return () => { window.speechSynthesis.onvoiceschanged = null; };
  }, []);

  const probarVoz = () => {
    const u = new SpeechSynthesisUtterance('Hola, esta es mi voz.');
    u.lang = 'es-CL';
    const v = voces.find((x) => x.name === voiceId);
    if (v) u.voice = v;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(u);
  };

  const entrar = async () => {
    setGuardando(true);
    try {
      // Persistimos la preferencia de voz en el backend antes de entrar
      await fetch(API + '/auth/voz', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${sesion.token}` },
        body: JSON.stringify({ voice_id: voiceId }),
      });
    } catch (e) {
      console.warn('No se pudo guardar la voz, se usará igual localmente.', e);
    } finally {
      setGuardando(false);
      onEntrar(voiceId);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 font-sans text-slate-100 px-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900/50 p-8 backdrop-blur-md shadow-2xl">
        <h1 className="text-xl font-black tracking-wider bg-gradient-to-r from-indigo-400 to-cyan-400 bg-clip-text text-transparent">
          Tu perfil
        </h1>

        <div className="mt-4 rounded-lg bg-slate-950 border border-slate-800 px-4 py-3">
          <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">Cuenta vinculada</span>
          <p className="text-sm font-semibold text-slate-200">{sesion.email}</p>
        </div>

        <div className="mt-5">
          <label className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">Voz del sistema</label>
          <div className="mt-1 flex gap-2">
            <select
              value={voiceId}
              onChange={(e) => setVoiceId(e.target.value)}
              className="flex-1 bg-slate-950 border border-slate-800 text-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-indigo-500/60"
            >
              {voces.length === 0 && <option>Cargando voces...</option>}
              {voces.map((v, i) => (
                <option key={i} value={v.name}>{v.name} ({v.lang})</option>
              ))}
            </select>
            <button
              onClick={probarVoz}
              className="px-3 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm transition-colors"
              title="Probar voz"
            >
              🔊
            </button>
          </div>
        </div>

        <button
          onClick={entrar}
          disabled={guardando}
          className="mt-6 w-full rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 py-2.5 text-sm font-bold text-white transition-colors active:scale-[0.99]"
        >
          {guardando ? 'Guardando...' : 'Entrar a la sala →'}
        </button>

        <button
          onClick={onCerrarSesion}
          className="mt-3 w-full text-center text-xs text-slate-500 hover:text-red-400 transition-colors"
        >
          Cerrar sesión
        </button>
      </div>
    </div>
  );
}
