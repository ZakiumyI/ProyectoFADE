import React, { useState } from 'react';

/*
 * Tarjeta de concepto, estilo ficha de mahjong.
 * Imagen desde /tarjetas/<glosa>.png (colócalas en public/tarjetas/).
 * El nombre del archivo debe ser el de la glosa. Si no existe, muestra la inicial.
 *
 * Prop 'tachada': marca la tarjeta como incorrecta SIN borrarla — borde rojo,
 * atenuada y con una línea sobre la palabra. Se puede destachar volviéndola a tocar.
 */
export function Tarjeta({ glosa, estado, tachada = false, seleccionada = false, onClick, size = 'md' }) {
  const [imgFalla, setImgFalla] = useState(false);
  const src = `/tarjetas/${encodeURIComponent(glosa)}.png`;

  const dims = size === 'sm' ? 'w-16 h-20' : size === 'lg' ? 'w-28 h-36' : 'w-20 h-24';
  const fuente = size === 'sm' ? 'text-[10px]' : 'text-xs';
  const colorEstado = { listo: 'bg-emerald-500', en_proceso: 'bg-amber-500', pendiente: 'bg-slate-400' }[estado];

  return (
    <div
      onClick={onClick}
      className={`relative ${dims} shrink-0 rounded-xl border-2 bg-slate-50 flex flex-col items-center justify-between p-1.5 shadow-md transition-all select-none
        ${tachada
          ? 'border-red-500 opacity-60'
          : seleccionada
            ? 'border-indigo-500 ring-2 ring-indigo-400/50'
            : 'border-slate-300 hover:border-indigo-400'}
        ${onClick ? 'cursor-pointer active:scale-95' : 'cursor-default'}`}
      title={estado ? `${glosa} (${estado})` : glosa}
    >
      {estado && <span className={`absolute top-1 right-1 h-2 w-2 rounded-full ${colorEstado}`} />}

      <div className="flex-1 flex items-center justify-center w-full overflow-hidden">
        {!imgFalla ? (
          <img src={src} alt={glosa} onError={() => setImgFalla(true)} className="max-h-full max-w-full object-contain" draggable={false} />
        ) : (
          <span className="text-2xl text-slate-400 font-black">{(glosa[0] || '?').toUpperCase()}</span>
        )}
      </div>

      <span className={`${fuente} font-bold w-full text-center truncate ${tachada ? 'text-red-500 line-through' : 'text-slate-700'}`}>
        {glosa}
      </span>

      {/* Línea diagonal roja cuando está tachada */}
      {tachada && (
        <span className="pointer-events-none absolute inset-0 flex items-center justify-center">
          <span className="block w-[130%] h-0.5 bg-red-500/70 rotate-[-18deg]" />
        </span>
      )}
    </div>
  );
}

/*
 * Tarjeta de LETRA (deletreo). Diseño distinto a la de concepto: ficha cuadrada,
 * ámbar, con la letra en grande. Deja claro visualmente que es deletreo, no una seña.
 */
export function TarjetaLetra({ letra, onClick }) {
  return (
    <div
      onClick={onClick}
      className={`relative h-14 w-11 shrink-0 rounded-lg border-2 border-amber-400/60 bg-amber-400/10 flex items-center justify-center shadow-md select-none ${onClick ? 'cursor-pointer active:scale-95' : ''}`}
      title={`letra ${letra}`}
    >
      <span className="text-2xl font-black text-amber-300 uppercase">{letra}</span>
    </div>
  );
}
