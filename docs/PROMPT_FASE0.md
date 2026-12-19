# Prompt fase 0: dejar todo listo

Pégalo en Claude Code abierto en `~/dev/hack-cchc` (o dile: "lee docs/PROMPT_FASE0.md y ejecútalo").

```
Lee CLAUDE.md y docs/ARCHITECTURE.md completos antes de hacer nada. Soy Sebastián, líder del equipo 9House en la Hack 2026 CChC, y estoy presencial. Paul sale esta noche, así que yo tomo su pieza (agentes) hasta que vuelva. Danilo y Gustavo trabajan remoto y van a hacer git pull de lo que dejes aquí.

Objetivo: terminar la FASE 0 completa antes de las 23:00. Al final cualquiera del equipo debe poder clonar, copiar su .env y tener API, base de datos y web corriendo. Muéstrame el plan en modo plan, espera mi ok y después ejecuta paso a paso. Haz commit al cerrar cada paso, con mensaje claro en español, y anota cada decisión técnica en docs/DECISIONES.md.

REGLAS
- No traemos trabajo previo: nada de copiar código de otros proyectos míos. Librerías y APIs públicas sí.
- Nunca escribas llaves ni secretos en archivos del repo ni los muestres completos en pantalla. Van en .env (ignorado por git). Mantén .env.example actualizado con los nombres, sin valores.
- Si un paso necesita que yo inicie sesión o haga clic en algo (Supabase, Vercel, Railway, Twilio), detente, dime exactamente qué hacer y espera.
- No cambies el contrato (contrato/*.schema.json) sin preguntarme.

PASO 1 · Entorno Python
- Crea .venv con Python 3.11 o superior, instala backend/requirements.txt y verifica que ifcopenshell e ifcclash importan.
- Corre scripts/validar_contrato.py; los 7 ejemplos deben dar OK.
- Agrega un Makefile con: make instalar, make validar, make api (uvicorn backend.app:app --reload), make datos (descargar + inspeccionar), make test.
- Agrega tests/test_api.py con pytest: /health responde, /hallazgos ordena por severidad, descartar sin motivo da 422.

PASO 2 · Base de datos (Supabase)
- Si tengo la CLI o el MCP de Supabase disponible, úsalo; si no, dime cómo crear el proyecto "compatibiliza-9house" (región São Paulo) y espera a que te pase URL y llaves en .env.
- Inicializa supabase/ en el repo y crea la migración inicial supabase/migrations/<fecha>_inicial.sql con estas tablas (la estructura se afina después; lo importante es que exista y siga el contrato):
  - proyectos (id uuid, nombre, creado_en)
  - revisiones (id, proyecto_id, especialidad, etiqueta ej. "estructura-B", ruta_ifc, creado_en)
  - hallazgos (id text "H-001", proyecto_id, tipo, severidad, estado, responsable, piso, datos jsonb con el objeto completo del contrato, creado_en, actualizado_en)
  - cambios (id text "C-001", proyecto_id, origen, autor, texto, datos jsonb, creado_en)
  - especialistas (id, proyecto_id, rol, telefono, nombre, creado_en). Son datos de la demo y se borran al terminar.
  - eventos (id, proyecto_id, tipo, detalle jsonb, creado_en): bitácora de todo lo que hace el agente, sirve para mostrar el avance.
- Activa RLS en todas las tablas sin políticas públicas: solo el backend escribe, con la llave de servicio.
- Crea dos buckets de Storage: "modelos" (ifc y glb) y "capturas" (imágenes de choques).
- Aplica la migración y siembra un proyecto "BIM4LCA oficinas" más los 6 hallazgos y el cambio de contrato/ejemplos/ (script scripts/sembrar_db.py).

PASO 3 · Backend conectado
- Crea backend/db.py: si SUPABASE_URL y SUPABASE_SERVICE_KEY existen, lee y escribe en Supabase; si no, usa memoria con los ejemplos (así nadie queda bloqueado).
- Haz que /hallazgos, /aprobar y /descartar usen db.py y registren un evento en cada acción.
- Agrega un Dockerfile (python:3.11-slim) que instale requirements y levante uvicorn en $PORT.

PASO 4 · Despliegue de la API
- Despliega la API en Railway con el Dockerfile (o Render si Railway da problemas). Detente cuando necesites que inicie sesión.
- Configura las variables de entorno en la plataforma y comprueba /health en la URL pública.

PASO 5 · Web base (para que Gustavo parta sobre algo vivo)
- En web/ crea una app Next.js con TypeScript y Tailwind.
- Página única "Bandeja": lista de hallazgos desde NEXT_PUBLIC_API_BASE_URL/hallazgos con tipo, severidad, responsable y estado, y botones aprobar y descartar (descartar pide motivo).
- Deja un espacio vacío a la derecha para el visor 3D, que hará Gustavo.
- Despliega en Vercel apuntando a la API pública. Detente si necesitas que inicie sesión.

PASO 6 · Datos
- Corre make datos. Dime qué IFC son del edificio de OFICINAS y qué trae cada uno (pisos, vigas, losas, ductos, cielos, unidades).
- No plantes errores todavía: propónme cómo plantar los seis de CLAUDE.md §4 y espera mi ok.

PASO 7 · Cierre de la fase 0
- Actualiza README.md con cómo levantar todo y las URLs públicas.
- Crea docs/SETUP_EQUIPO.md con los pasos para Danilo y Gustavo: clonar, crear .env (las llaves se las paso yo por privado), make instalar, make api, cómo correr la web.
- Etiqueta el commit como fase-0 y haz push.
- Dame un resumen final: qué quedó funcionando, URLs, qué falta y qué le toca a cada uno ahora.
```
