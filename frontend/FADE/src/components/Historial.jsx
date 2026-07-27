import React, { useEffect, useRef } from 'react';

function Burbuja({ m }) {
  const esSordo = m.origen === 'sordo';
  const acento = esSordo ? 'text-indigo-300' : 'text-cyan-300';
  const chip = esSordo
    ? 'bg-indigo-500/15 border-indigo-400/40 text-indigo-100'
    : 'bg-cyan-500/15 border-cyan-400/40 text-cyan-100';

  return (
    <div className={`flex ${esSordo ? 'justify-start' : 'justify-end'}`}>
      <div
        className={`max-w-[88%] rounded-2xl px-3 py-2.5 border ${
          esSordo ? 'bg-indigo-600/10 border-indigo-500/30 rounded-tl-sm' : 'bg-cyan-600/10 border-cyan-500/30 rounded-tr-sm'
        }`}
      >
        <div className={`text-[10px] font-bold uppercase tracking-wider ${acento}`}>
          {esSordo ? '🤟 Señas' : '🎙️ Voz'}
        </div>

        {/* LSCh arriba, destacado como fichas */}
        <div className="mt-1.5">
          <span className="text-[9px] font-bold uppercase tracking-wider text-slate-400">LSCh</span>
          <div className="mt-1 flex flex-wrap gap-1.5">
            {m.glosas?.length > 0
              ? m.glosas.map((g, i) => (
                  <span key={i} className={`rounded-md border px-2 py-0.5 text-sm font-bold ${chip}`}>{g}</span>
                ))
              : <span className="text-sm text-slate-500">—</span>}
          </div>
        </div>

        {/* Español abajo, mismo tamaño */}
        <div className="mt-2.5 border-t border-white/5 pt-2">
          <span className="text-[9px] font-bold uppercase tracking-wider text-slate-400">Español</span>
          <p className="mt-0.5 text-sm text-slate-100 leading-snug">{m.texto}</p>
        </div>
      </div>
    </div>
  );
}

export function Historial({ mensajes }) {
  const finRef = useRef(null);
  useEffect(() => { finRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [mensajes]);

  return (
    <div className="flex flex-col h-full w-full min-h-0">
      <div className="flex items-center justify-between mb-3 shrink-0">
        <h2 className="text-sm font-black text-slate-200 uppercase tracking-wider">Conversación</h2>
        <span className="text-[11px] text-slate-500">{mensajes.length} mensaje(s)</span>
      </div>

      <div className="flex-1 min-h-0 overflow-y-auto space-y-3 pr-1">
        {mensajes.length === 0 && (
          <p className="text-sm text-slate-500 text-center mt-8">
            Aquí aparecerá la conversación:<br />lo que se dice en señas y lo que se dice por voz.
          </p>
        )}
        {mensajes.map((m) => <Burbuja key={m.id} m={m} />)}
        <div ref={finRef} />
      </div>
    </div>
  );
}
