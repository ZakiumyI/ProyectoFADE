import React, { useState } from 'react';

const API = 'http://127.0.0.1:8000';

export function Login({ onAutenticado }) {
  const [modo, setModo] = useState('login'); // 'login' | 'registro'
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [cargando, setCargando] = useState(false);

  const enviar = async () => {
    if (cargando) return;
    setError('');
    setCargando(true);
    try {
      const ruta = modo === 'login' ? '/auth/login' : '/auth/registrar';
      const resp = await fetch(API + ruta, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });
      const datos = await resp.json();
      if (!resp.ok) throw new Error(datos.detail || 'No se pudo autenticar.');
      onAutenticado(datos); // { token, email, voice_id }
    } catch (e) {
      // Si el fetch ni siquiera conecta, el mensaje suele ser "Failed to fetch"
      setError(e.message === 'Failed to fetch' ? 'No hay conexión con el servidor.' : e.message);
    } finally {
      setCargando(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 font-sans text-slate-100 px-4">
      <div className="w-full max-w-sm rounded-2xl border border-slate-800 bg-slate-900/50 p-8 backdrop-blur-md shadow-2xl">
        <h1 className="text-2xl font-black tracking-wider bg-gradient-to-r from-indigo-400 to-cyan-400 bg-clip-text text-transparent text-center">
          Proyecto FADE
        </h1>
        <p className="mt-1 text-center text-xs text-slate-500">
          {modo === 'login' ? 'Inicia sesión para entrar a la sala' : 'Crea tu cuenta'}
        </p>

        <div className="mt-6 space-y-3">
          <div>
            <label className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">Correo</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && enviar()}
              placeholder="tu@correo.cl"
              className="mt-1 w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-indigo-500/60"
            />
          </div>
          <div>
            <label className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">Contraseña</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && enviar()}
              placeholder="••••••••"
              className="mt-1 w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-indigo-500/60"
            />
          </div>

          {error && (
            <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2">
              {error}
            </p>
          )}

          <button
            onClick={enviar}
            disabled={cargando}
            className="w-full rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 py-2.5 text-sm font-bold text-white transition-colors active:scale-[0.99]"
          >
            {cargando ? 'Procesando...' : modo === 'login' ? 'Ingresar' : 'Registrarme'}
          </button>
        </div>

        <button
          onClick={() => { setModo(modo === 'login' ? 'registro' : 'login'); setError(''); }}
          className="mt-4 w-full text-center text-xs text-slate-400 hover:text-cyan-400 transition-colors"
        >
          {modo === 'login' ? '¿No tienes cuenta? Regístrate' : '¿Ya tienes cuenta? Inicia sesión'}
        </button>
      </div>
    </div>
  );
}
