import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx' // Aquí llamaremos a tu interfaz
import './style.css'        // Aquí cargamos Tailwind

ReactDOM.createRoot(document.getElementById('app')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)