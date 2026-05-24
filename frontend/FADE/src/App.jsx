import React, { useState } from 'react'
import { CapturadorCamera } from './components/CapturadorCamera' // <- Importamos el componente nuevo

function App() {
  const [pantallaMovil, setPantallaMovil] = useState('camara')

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 font-sans text-slate-100">
      
      {/* HEADER / NAVBAR PRINCIPAL */}
      <header className="flex items-center justify-between border-b border-slate-800 bg-slate-900/50 px-6 py-4 backdrop-blur-md">
        <div className="flex items-center gap-3">
          <div className="h-3 w-3 animate-pulse rounded-full bg-emerald-500" />
          <h1 className="text-xl font-black tracking-wider bg-gradient-to-r from-indigo-400 to-cyan-400 bg-clip-text text-transparent">
            Proyecto FADE
          </h1>
        </div>
        <span className="rounded-full bg-indigo-500/10 px-3 py-1 text-xs font-semibold text-indigo-400 border border-indigo-500/20">
          v1.0 - Modo Unificado
        </span>
      </header>

      {/* SELECTOR DE PANTALLA PARA MÓVILES */}
      <div className="flex border-b border-slate-800 bg-slate-900 md:hidden">
        <button 
          onClick={() => setPantallaMovil('camara')}
          className={`flex-1 py-3 text-center text-sm font-bold transition-colors ${pantallaMovil === 'camara' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:bg-slate-800'}`}
        >
          🤟 Mi Cámara (Señas ➔ Texto)
        </button>
        <button 
          onClick={() => setPantallaMovil('voz')}
          className={`flex-1 py-3 text-center text-sm font-bold transition-colors ${pantallaMovil === 'voz' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:bg-slate-800'}`}
        >
          🎙️ Escuchar (Voz ➔ Texto)
        </button>
      </div>

      {/* CONTENEDOR PRINCIPAL */}
      <main className="flex-1 grid grid-cols-1 md:grid-cols-2 divide-y md:divide-y-0 md:divide-x divide-slate-800">
        
        {/* IZQUIERDA: CAPTURADOR (MÓDULO 1) */}
        <section className={`p-6 flex flex-col justify-center items-center ${pantallaMovil === 'camara' ? 'flex' : 'hidden md:flex'}`}>
          {/* Reemplazamos la caja vacía por nuestro componente real */}
          <CapturadorCamera />
        </section>

        {/* DERECHA: REPRODUCTOR / ESCUCHAR (MÓDULO 3) */}
        <section className={`p-6 bg-slate-900/20 flex flex-col justify-between ${pantallaMovil === 'voz' ? 'flex' : 'hidden md:flex'}`}>
          <div className="flex-1 flex flex-col items-center justify-center gap-6">
            <button className="h-32 w-32 rounded-full bg-slate-900 border-4 border-cyan-500/30 flex items-center justify-center shadow-lg hover:border-cyan-400 shadow-cyan-500/5 transition-all group active:scale-95">
              <span className="text-4xl group-hover:scale-110 transition-transform">🎙️</span>
            </button>
            <p className="text-sm font-medium text-slate-400 text-center max-w-xs">
              Presiona para escuchar a la otra persona (Voz a Texto con Whisper)
            </p>
          </div>

          <div className="mt-6 w-full max-w-xl mx-auto rounded-xl bg-slate-900/80 p-4 border border-slate-800">
            <span className="text-xs font-bold text-cyan-400 uppercase tracking-wider">Lo que la otra persona dice (Voz detectada):</span>
            <p className="mt-2 text-lg font-semibold text-slate-200">
              "Hola, buenos días, ¿en qué te puedo ayudar?"
            </p>
          </div>
        </section>

      </main>
    </div>
  )
}

export default App