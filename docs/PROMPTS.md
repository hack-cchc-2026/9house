# Prompts para arrancar Claude Code

Primero copia `CLAUDE.md` en la raíz del repo de la organización y haz commit. Cada integrante abre Claude Code en su copia del repo y pega su prompt.

---

## Sebastián (primer prompt)

```
Lee CLAUDE.md completo antes de hacer nada. Soy Sebastián, líder del equipo 9House en la Hack 2026 CChC. Estoy presencial y también programo. Mi pieza es D: datos, integración y demo, y soy respaldo de la pieza B (agentes).

La estructura del repo, el contrato (contrato/*.schema.json con ejemplos), una API mínima (backend/app.py) y los scripts descargar_datos.py, inspeccionar.py y validar_contrato.py ya existen. La fase 0 vence a las 23:00.

1. Crea el entorno (.venv), instala backend/requirements.txt y corre scripts/validar_contrato.py.
2. Corre scripts/descargar_datos.py y scripts/inspeccionar.py. Dime qué IFC son del edificio de OFICINAS y qué trae cada uno (pisos, vigas, losas, ductos, cielos).
3. Con eso, propónme en modo plan cómo plantar los seis errores de CLAUDE.md §4 de forma realista y espera mi ok.
4. Deja instrucciones para desplegar la API (Railway o Fly) y anota las decisiones en docs/DECISIONES.md.

Commit después de cada paso, con mensaje claro en español.
```

## Sebastián (segundo prompt, cuando la inspección esté lista)

```
Con lo que reportó scripts/inspeccionar.py, escribe scripts/plantar_errores.py: copia los IFC de data/ifc/original/ a data/ifc/demo/ y planta los seis errores de CLAUDE.md §4 de forma realista (mover o cambiar dimensiones de elementos existentes, no inventar edificios). Documenta cada uno en docs/ERRORES_PLANTADOS.md con GlobalId, piso, qué cambiaste y qué debería detectar el motor.

Después scripts/generar_rev_b.py: desde data/ifc/demo/, baja la altura de una viga del piso 3 a 0,70 m de modo que choque con un ducto de clima. Esa es la revisión B para el cambio en vivo.

Por último scripts/demo_e2e.py: llama a la API y muestra en consola el flujo de la fase actual. Debe fallar claro si algo no está.
```

---

## Danilo · Motor (pieza A)

```
Lee CLAUDE.md completo. Soy Danilo y mi pieza es A: el motor del gemelo (backend/motor/). Trabajo en ramas fN-motor-<tema>.

Fase 0 (vence vie 23:00): abrir los IFC de data/ifc/original/ (oficinas), GET /proyecto con elementos por especialidad y piso, y convertir los IFC a .glb para el visor con el mapeo GlobalId → malla. Pásale a Gustavo la ruta de los .glb.
Fase 1 (vence sáb 03:00): choques arquitectura×estructura, estructura×clima y arquitectura×clima con ifcclash o ifcopenshell.geom.tree; GET /hallazgos con el formato de contrato/hallazgo.schema.json; guardar en Supabase.
Fase 2 (vence sáb 10:00): reglas cielo_bajo_altura, holgura_mantencion, losa_sin_pasada, muro_sobre_pilar y vano_distinto, con severidad y responsable. Prueba: los seis errores de docs/ERRORES_PLANTADOS.md deben salir arriba.

Primero verifica la API de IfcOpenShell instalada y muéstrame un plan corto. Después sigue con las fases 5, 6, 7 y 8 de CLAUDE.md §7.
```

## Paul · Agentes (pieza B)

```
Lee CLAUDE.md completo. Soy Paul y mi pieza es B: los agentes (backend/agentes/). Trabajo en ramas fN-agentes-<tema>. Mientras el motor no esté, usa contrato/ejemplos/.

Fase 0: orquestador con la API de Claude (modelo desde ANTHROPIC_MODEL) y herramientas que llaman a los endpoints del motor, con salida validada contra contrato/*.schema.json.
Fase 3 (vence sáb 12:00): agente redactor que llena "observacion", "consulta" (RDI numerada, con eje y piso) y "responsable" de cada hallazgo, en español técnico de obra.
Fase 5 (vence sáb 18:00): transcribir un audio y convertirlo en un "cambio" del contrato; si es ambiguo, generar una pregunta de vuelta. Redactar los avisos a cada especialista afectado.
Fase 6 (vence sáb 22:00): agente de alternativas que solo usa el catálogo cerrado de CLAUDE.md §4, con parámetros; lo que toca estructura va marcado "requiere calculista".

Muéstrame un plan corto antes de programar.
```

## Gustavo · Web y WhatsApp (pieza C)

```
Lee CLAUDE.md completo. Soy Gustavo y mi pieza es C: web/ (Next.js en Vercel) y backend/canales/. Trabajo en ramas fN-canales-<tema>. WhatsApp se construye desde cero (no reutilizar código anterior). Mientras la API no esté, usa contrato/ejemplos/.

Fase 0 (vence vie 23:00): web desplegada con visor 3D que carga los .glb que entrega Danilo.
Fase 1 (vence sáb 03:00): bandeja con la lista de hallazgos; clic lleva la cámara al choque y resalta los dos elementos por GlobalId.
Fase 3 (vence sáb 12:00): aprobar y descartar (descartar pide motivo) y panel con las cinco preguntas de CLAUDE.md §3.
Fase 4 (vence sáb 15:00): QR por rol (Arquitecto, Calculista, Clima) que abre WhatsApp con el texto del rol; al aprobar, enviar el mensaje con la imagen del choque; modo de respaldo que muestra los mensajes en pantalla. Revisa primero CLAUDE.md §8 sobre el sandbox de Twilio.
Fase 5 (vence sáb 18:00): webhook POST /webhooks/whatsapp que recibe audios y los pasa al agente; el cambio aparece en vivo en la bandeja.

Muéstrame un plan corto antes de programar.
```
