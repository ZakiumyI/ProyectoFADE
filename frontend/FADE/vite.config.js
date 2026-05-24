import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
  ],
  // Agrega este bloque para resolver el problema de compatibilidad con MediaPipe
  optimizeDeps: {
    include: ['@mediapipe/holistic', '@mediapipe/camera_utils'],
  },
})