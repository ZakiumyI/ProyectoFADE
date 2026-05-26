import React, { useState, useEffect } from 'react'
import { CapturadorCamera } from './components/CapturadorCamera'
import { ModuloAudio } from './components/ModuloAudio' 

function App() {
  const [pantallaMovil, setPantallaMovil] = useState('camara')
  
  // NUEVO: Estados para controlar el WebSocket único global
  const [socket, setSocket] = useState(null)
  const [conectado, setConectado] = useState(false)

  // NUEVO: Efecto para abrir el cable hacia el backend al cargar la app
  useEffect(() => {
    // Apuntamos exactamente al endpoint que definiste en FastAPI
    const ws = new WebSocket('ws://127.0.0.1:8000/ws/senas')

    ws.onopen = () => {
      console.log("[WS] Conectado al backend unificado exitosamente.");
      setConectado(true)
    }

    ws.onclose = () => {
      console.log("[WS] Conexión con el backend cerrada.");
      setConectado(false)
    }

    ws.onerror = (error) => {
      console.error("[WS] Error detectado en el canal:", error)
    }

    setSocket(ws)

    // Limpieza al cerrar o recargar la app
    return () => {
      ws.close()
    }
  }, [])

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 font-sans text-slate-100">
      
      {/* HEADER / NAVBAR PRINCIPAL */}
      <header className="flex items-center justify-between border-b border-slate-800 bg-slate-900/50 px-6 py-4 backdrop-blur-md">
        <div className="flex items-center gap-3">
          {/* El indicador cambia dinámicamente de color según el estado real del socket */}
          <div className={`h-3 w-3 rounded-full ${conectado ? 'bg-emerald-500 animate-pulse' : 'bg-red-500'}`} />
          <h1 className="text-xl font-black tracking-wider bg-gradient-to-r from-indigo-400 to-cyan-400 bg-clip-text text-transparent">
            Proyecto FADE
          </h1>
        </div>
        <span className={`rounded-full px-3 py-1 text-xs font-semibold border ${
          conectado 
            ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' 
            : 'bg-red-500/10 text-red-400 border-red-500/20'
        }`}>
          {conectado ? '● Canal En Línea' : '○ Servidor Desconectado'}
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
        
        {/* IZQUIERDA: CAPTURADOR DE SEÑAS (MÓDULO 1) */}
        <section className={`p-6 flex flex-col justify-center items-center ${pantallaMovil === 'camara' ? 'flex' : 'hidden md:flex'}`}>
          {/* Le pasamos el socket listo a la cámara por si lo requiere */}
          <CapturadorCamera socket={socket} />
        </section>

        {/* DERECHA: PROCESADOR DE AUDIO Y VOZ (MÓDULO 3 MODULARIZADO) */}
        <section className={`p-6 bg-slate-900/20 flex flex-col justify-between ${pantallaMovil === 'voz' ? 'flex' : 'hidden md:flex'}`}>
          {/* CORRECCIÓN CRÍTICA: Ahora sí le inyectamos el socket por las props */}
          <ModuloAudio socket={socket} />
        </section>

      </main>
    </div>
  )
}

export default App