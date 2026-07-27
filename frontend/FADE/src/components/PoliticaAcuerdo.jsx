import React, { useState } from 'react';

const API = 'http://127.0.0.1:8000';

export function PoliticaAcuerdo({ sesion, onAceptado, onCerrarSesion }) {
  const [aceptaTerminos, setAceptaTerminos] = useState(false);
  const [consienteDatos, setConsienteDatos] = useState(false);
  const [error, setError] = useState('');
  const [enviando, setEnviando] = useState(false);

  const continuar = async () => {
    if (!aceptaTerminos || enviando) return;
    setError('');
    setEnviando(true);
    try {
      const resp = await fetch(API + '/auth/consentimiento', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${sesion.token}` },
        body: JSON.stringify({ acepta_terminos: aceptaTerminos, consiente_datos: consienteDatos }),
      });
      // Token vencido o inválido: la sesión guardada quedó obsoleta -> volver al login
      if (resp.status === 401) {
        onCerrarSesion();
        return;
      }
      const datos = await resp.json();
      if (!resp.ok) throw new Error(datos.detail || 'No se pudo guardar el consentimiento.');
      onAceptado(datos); // { acepto_terminos, consiente_datos, politica_aceptada, politica_vigente }
    } catch (e) {
      setError(e.message === 'Failed to fetch' ? 'No hay conexión con el servidor.' : e.message);
    } finally {
      setEnviando(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 font-sans text-slate-100 px-4 py-8">
      <div className="w-full max-w-lg rounded-2xl border border-slate-800 bg-slate-900/50 p-8 backdrop-blur-md shadow-2xl">
        <h1 className="text-xl font-black tracking-wider bg-gradient-to-r from-indigo-400 to-cyan-400 bg-clip-text text-transparent">
          Política de uso y datos
        </h1>

        <div className="mt-4 space-y-3 text-sm text-slate-300 max-h-64 overflow-y-auto pr-2 leading-relaxed">
          <p>
            Proyecto FADE es una herramienta de traducción entre Lengua de Señas Chilena y voz.
            Para funcionar, la cámara procesa <strong>puntos de referencia (landmarks)</strong> de
            tus manos, cuerpo y rostro. El video <strong>no se guarda ni se envía</strong>: solo
            esos puntos numéricos se usan en el momento para traducir.
          </p>
          <p>
            Estos landmarks son <strong>datos personales de carácter biométrico</strong>. En Chile,
            la Ley 21.719 exige tu consentimiento expreso e informado para tratarlos, y que solo se
            usen para el fin que aceptaste.
          </p>
          <p className="text-slate-400">
            Esta es una aplicación en fase de prueba (PoC). Puedes retirar tu consentimiento en
            cualquier momento desde tu perfil.
          </p>
        </div>

        <div className="mt-5 space-y-3">
          {/* Obligatorio: términos de uso */}
          <label className="flex items-start gap-3 rounded-lg bg-slate-950 border border-slate-800 p-3 cursor-pointer">
            <input
              type="checkbox"
              checked={aceptaTerminos}
              onChange={(e) => setAceptaTerminos(e.target.checked)}
              className="mt-0.5 h-4 w-4 accent-indigo-500"
            />
            <span className="text-sm text-slate-200">
              He leído y acepto los términos de uso y el tratamiento de mis landmarks para traducir
              en tiempo real. <span className="text-red-400">(obligatorio)</span>
            </span>
          </label>

          {/* Opcional y SEPARADO: aportar datos para entrenar */}
          <label className="flex items-start gap-3 rounded-lg bg-slate-950 border border-slate-800 p-3 cursor-pointer">
            <input
              type="checkbox"
              checked={consienteDatos}
              onChange={(e) => setConsienteDatos(e.target.checked)}
              className="mt-0.5 h-4 w-4 accent-cyan-500"
            />
            <span className="text-sm text-slate-200">
              Acepto que, cuando confirme que una traducción fue correcta, esos landmarks se guarden
              para <strong>mejorar y entrenar el modelo</strong>. <span className="text-slate-500">(opcional)</span>
            </span>
          </label>

          {error && (
            <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2">
              {error}
            </p>
          )}

          <button
            onClick={continuar}
            disabled={!aceptaTerminos || enviando}
            className="w-full rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 disabled:cursor-not-allowed py-2.5 text-sm font-bold text-white transition-colors active:scale-[0.99]"
          >
            {enviando ? 'Guardando...' : 'Aceptar y continuar'}
          </button>

          <button
            onClick={onCerrarSesion}
            className="w-full text-center text-xs text-slate-500 hover:text-red-400 transition-colors"
          >
            Cerrar sesión
          </button>
        </div>
      </div>
    </div>
  );
}
