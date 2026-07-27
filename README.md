# Proyecto FADE

Traductor bidireccional entre **Lengua de Señas Chilena (LSCh)** y **voz/español**.

- **Señas → Voz (S2N):** la cámara captura landmarks con MediaPipe, un intérprete los convierte en glosas, se consolidan en una oración, se traduce a español y se sintetiza voz.
- **Voz → Señas (N2S):** el micrófono transcribe voz, y el texto se descompone en glosas con gramática LSCh (para un avatar).

> **Estado actual:** el intérprete de señas (Módulo 1.2) es un **módulo falso** (`InterpreteFalso`) que emite un guion fijo. Todo el resto del pipeline es real. El objetivo de esta etapa es tener la infraestructura completa montada antes de entrenar el modelo de IA.

---

## Arquitectura

Flujo **S2N** (señas → voz):

```
Cámara → 1.1 procesador_tramas → sesion_captura (ventaneo + timeout)
       → 1.2 interprete_senas → 1.3 consolidador_oracion
       → 2.0 traductor_central → 3.0 modulo_audio_pasarela → voz
```

Flujo **N2S** (voz → señas):

```
Micrófono → 2.0 traductor_central → glosas LSCh
```

La **intención/modalidad** de la oración (enunciativa, interrogativa, imperativa, etc.) se calcula **una sola vez sobre el segmento completo** al cerrar, no seña por seña.

El cierre de una oración se dispara por **timeout de reposo** (2 s sin señas).

---

## Estructura de carpetas

```
ProyectoFADE/
├── backend/
│   ├── main.py                     # HTTP (auth) + WebSocket de la sala
│   ├── auth.py                     # Login/registro (SQLite + pbkdf2 + token HMAC)
│   ├── crear_usuario.py            # Crea usuarios desde terminal
│   ├── procesador_tramas.py        # 1.1 — parsea el frame (1629 floats)
│   ├── interprete_senas.py         # 1.2 — contrato + InterpreteFalso
│   ├── sesion_captura.py           # Ventaneo + timeout + estados (por conexión)
│   ├── consolidador_oracion.py     # 1.3 — junta glosas en una oración
│   ├── traductor_central.py        # 2.0 — glosas ↔ español
│   ├── modulo_audio_pasarela.py    # 3.0 — payload de voz (velocidad/tono)
│   ├── simulador_modulo12.py       # Test sin cámara (frames dummy)
│   ├── test_consolidador.py
│   ├── test_integracion_pipeline.py
│   └── requirements.txt
└── frontend/
    └── src/
        ├── App.jsx                 # Gating login → perfil → sala
        └── components/
            ├── Login.jsx
            ├── Perfil.jsx
            ├── CapturadorCamera.jsx
            └── ModuloAudio.jsx
```

### Formato del vector de landmarks (1629 floats)

```
manoIzq(21×3=63) + manoDer(21×3=63) + pose(33×3=99) + cara(468×3=1404) = 1629
```

---

## Puesta en marcha

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Crear el usuario de prueba y levantar el servidor:

```bash
python crear_usuario.py            # test@fade.cl / clave123
uvicorn main:app --reload
```

El servidor queda en `http://127.0.0.1:8000`. Al primer arranque se crea `fade.db` solo.

### Frontend

Requiere Node 18+. Con un proyecto Vite + React ya creado:

```bash
cd frontend
npm install
npm install tailwindcss @tailwindcss/vite
npm run dev
```

- `vite.config.js`: agregar el plugin `tailwindcss()`.
- `src/index.css`: dejar solo `@import "tailwindcss";`.
- **MediaPipe se carga por CDN**, no por npm. Agregar en `index.html`:

```html
<script src="https://cdn.jsdelivr.net/npm/@mediapipe/camera_utils/camera_utils.js" crossorigin="anonymous"></script>
<script src="https://cdn.jsdelivr.net/npm/@mediapipe/drawing_utils/drawing_utils.js" crossorigin="anonymous"></script>
<script src="https://cdn.jsdelivr.net/npm/@mediapipe/holistic/holistic.js" crossorigin="anonymous"></script>
```

---

## Uso

1. Registrarse o entrar con `test@fade.cl` / `clave123`.
2. Elegir voz en la pantalla de perfil y entrar a la sala.
3. **Señas:** al capturar, los conceptos aparecen en vivo; tras 2 s de reposo la oración se cierra, se traduce y se reproduce. Botón **Grabar nueva** para la siguiente. Botón **🔊** para repetir el audio.
4. **Voz:** el micrófono transcribe y muestra las glosas en gramática LSCh.

---

## Tests

```bash
cd backend
python test_consolidador.py
python -m unittest test_integracion_pipeline
python simulador_modulo12.py       # requiere el servidor corriendo
```

---

## Seguridad y privacidad (pendiente para producción)

Esto es un **PoC**. Antes de exponerlo públicamente:

- Servir por **HTTPS/WSS** (hoy el token viaja en claro).
- Definir `FADE_SECRET` por variable de entorno (no el valor por defecto).
- Los landmarks son **datos personales** (biométricos). En Chile, la **Ley 21.719** entra en vigencia plena el **1 de diciembre de 2026** y exige consentimiento expreso e informado y limitación de finalidad para este tipo de datos. Cualquier recolección para entrenar la IA debe ser **opt-in explícito**.

---

## Roadmap

- [ ] Reemplazar `InterpreteFalso` por el modelo real (Módulo 1.2).
- [ ] Módulo de captura y etiquetado para construir el dataset LSCh.
- [ ] Recolección opt-in de segmentos confirmados por el usuario (con consentimiento).
- [ ] Reemplazar el traductor heurístico por un LLM.
