import React, { useState, useEffect } from 'react';
import { Tarjeta } from './Tarjeta';

const API = 'http://127.0.0.1:8000';
const ESTADOS = ['todos', 'listo', 'en_proceso', 'pendiente'];

export function Diccionario({ sesion }) {
  const [conceptos, setConceptos] = useState([]);
  const [busqueda, setBusqueda] = useState('');
  const [filtro, setFiltro] = useState('todos');
  const [cargando, setCargando] = useState(true);
  const [nueva, setNueva] = useState('');
  const [msg, setMsg] = useState('');

  const cargar = async () => {
    setCargando(true);
    try {
      const r = await fetch(`${API}/diccionario`, { headers: { Authorization: `Bearer ${sesion.token}` } });
      const d = await r.json();
      setConceptos(d.conceptos || []);
    } catch {
      setMsg('No se pudo cargar el diccionario.');
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => { cargar(); /* eslint-disable-next-line */ }, []);

  const solicitar = async () => {
    const g = nueva.trim().toLowerCase();
    if (!g) return;
    setMsg('');
    try {
      const r = await fetch(`${API}/diccionario`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${sesion.token}` },
        body: JSON.stringify({ glosa: g }),
      });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || 'No se pudo solicitar.');
      setNueva('');
      setMsg(`"${g}" agregada como solicitud (queda en estado pendiente).`);
      cargar();
    } catch (e) {
      setMsg(e.message);
    }
  };

  const filtrados = conceptos.filter(
    (c) => (filtro === 'todos' || c.estado === filtro) && c.glosa.includes(busqueda.trim().toLowerCase())
  );

  return (
    <div className="max-w-5xl mx-auto w-full">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg font-black text-slate-100">Diccionario de conceptos</h2>
        <span className="text-xs text-slate-500">{filtrados.length} de {conceptos.length}</span>
      </div>

      {/* Filtros */}
      <div className="mt-4 flex flex-wrap gap-3 items-center">
        <input
          value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)}
          placeholder="Buscar palabra..."
          className="flex-1 min-w-[180px] bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-indigo-500/60"
        />
        <div className="flex gap-1">
          {ESTADOS.map((e) => (
            <button
              key={e}
              onClick={() => setFiltro(e)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                filtro === e ? 'bg-indigo-600 text-white' : 'bg-slate-900 text-slate-400 border border-slate-800 hover:bg-slate-800'
              }`}
            >
              {e}
            </button>
          ))}
        </div>
      </div>

      {/* Leyenda de estados */}
      <div className="mt-3 flex gap-4 text-[11px] text-slate-500">
        <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-emerald-500" /> listo</span>
        <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-amber-500" /> en proceso</span>
        <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-slate-400" /> pendiente</span>
      </div>

      {/* Cuadrícula de tarjetas */}
      <div className="mt-4 flex flex-wrap gap-3">
        {cargando && <p className="text-sm text-slate-500">Cargando...</p>}
        {!cargando && filtrados.length === 0 && <p className="text-sm text-slate-500">Sin resultados.</p>}
        {filtrados.map((c) => (
          <Tarjeta key={c.id} glosa={c.glosa} estado={c.estado} />
        ))}
      </div>

      {/* Solicitar palabra nueva */}
      <div className="mt-8 rounded-xl bg-slate-900/60 border border-indigo-500/20 p-4">
        <span className="text-[11px] font-bold text-indigo-400 uppercase tracking-wider block">Solicitar palabra nueva</span>
        <p className="mt-1 text-xs text-slate-500">
          Se agrega como <strong>solicitud</strong> en estado pendiente. No se entrena todavía: se necesita
          un conjunto de ejemplos antes de que el modelo la reconozca.
        </p>
        <div className="mt-3 flex gap-2">
          <input
            value={nueva}
            onChange={(e) => setNueva(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && solicitar()}
            placeholder="ej. perro"
            className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-indigo-500/60"
          />
          <button onClick={solicitar} className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 text-sm font-bold text-white transition-colors">
            Solicitar
          </button>
        </div>
        {msg && <p className="mt-2 text-xs text-cyan-400">{msg}</p>}
      </div>
    </div>
  );
}
