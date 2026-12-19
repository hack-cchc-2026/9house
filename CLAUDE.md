# Compatibiliza · Hack 2026 CChC

Contexto para cualquier sesión de Claude Code en este repo. Léelo entero antes de tocar código.

## 1. Dónde estamos

- Hackatón **Hack 2026 CChC** (Cámara Chilena de la Construcción), Santiago, 18–20 de diciembre de 2026.
- Track 01: **Agentes para el desarrollo del proyecto** (coordinación de diseño, especialidades y cambios que siguen ocurriendo durante la obra).
- Equipo **9House**: Sebastián Vargas (presencial, líder), Danilo Naranjo, Paul Núñez y Gustavo Inostroza (remotos).
- **Entrega: domingo 20 a las 09:00** (hora de Chile), en el repositorio de GitHub de la organización. Código congelado a las 07:30.
- Presentación: 5 minutos más preguntas ante el jurado de preselección. A las 12:00 anuncian el top 10 y la final.

## 2. Reglas que no se pueden romper

1. **No traemos trabajo previo.** Todo el código de este repo se escribe durante el evento. No copies código de otros proyectos del equipo (tampoco de "Sculptor"). Sí se pueden usar librerías y APIs públicas.
2. Ningún dato personal real sin autorización. Los teléfonos de los jueces solo se usan durante la demo y se borran después.
3. El jurado y **agentes de la organización revisan el repo** y preguntan "¿por qué esta arquitectura?" y "¿cómo escala?". Cada decisión técnica importante se anota en `docs/DECISIONES.md` (una línea de contexto, la decisión y por qué).
4. `main` siempre funciona y está desplegado. Se trabaja en ramas `fN-<pieza>-<tema>` (ej. `f1-motor-clash`) y se mezcla a `main` solo si la demo de esa fase corre.
5. Commits pequeños y frecuentes, con mensajes claros en español. El historial es la evidencia del "avance construido", que vale 30% de la nota.

## 3. El producto

**Enfoque (sábado 19, después de la mentoría): ningún cambio se pierde.** Cada cambio entra por WhatsApp (audio, texto o foto), se compara con el plano digital, llega solo a los afectados y queda registrado como respaldo. La detección de choques es el motor; el producto es el registro de cambios del proyecto.

- Dolor: cuando un especialista cambia algo, rompe el trabajo de otro y nadie se entera hasta que aparece en la obra.
- Por qué la gente registra: sin registro, un trabajo adicional no se cobra. La bitácora es su respaldo.
- La foto se guarda como evidencia; no se interpreta. Los conflictos se detectan contra el modelo, con código.
- Fuera de alcance: planificación semanal, control de avance, cámaras, planos en papel.

**Compatibiliza es el coordinador de proyecto que no duerme.** Un agente que:

1. **Percibe:** lee los modelos IFC de arquitectura, estructura y clima (y algunas láminas PDF) y arma un solo gemelo del proyecto. Escucha los cambios que los especialistas mandan por WhatsApp (texto o audio).
2. **Decide:** un motor determinista detecta choques, holguras y reglas de consistencia; los prioriza y asigna a la especialidad responsable.
3. **Actúa:** propone alternativas de solución, las aplica en una copia del modelo y el motor verifica que no generen choques nuevos. Calcula el costo de cada alternativa y redacta la consulta al especialista.
4. **Deja todo listo:** el coordinador aprueba con un toque; el especialista recibe la consulta por WhatsApp con la imagen del choque. Cuando algo cambia, solo se avisa a los afectados.

**Regla de oro:** la IA lee, interpreta, propone y redacta. El código calcula geometría, choques y costos, y verifica cada alternativa. La persona aprueba. La IA nunca cambia geometría sin verificación del motor, y nada sale a un especialista sin aprobación.

**Las cinco preguntas del jurado** (deben verse en la app y en el pitch):

| Pregunta | Respuesta |
| --- | --- |
| ¿Quién es su dueño? | El coordinador de proyecto o BIM |
| ¿Cómo actúa? | Al subir un proyecto y con cada cambio que llega por WhatsApp o nueva revisión |
| ¿Hasta dónde llega sola? | Detecta, propone, verifica y redacta; no envía ni aprueba sin el coordinador; lo que toca estructura va al calculista |
| ¿Cómo se corrige? | Cada descarte con motivo se vuelve regla; cada hallazgo muestra su evidencia |
| ¿Qué necesita en una empresa real? | Modelos o planos por especialidad, la lista de especialistas con su WhatsApp y una tabla de precios unitarios |

## 4. Alcance (para que sea viable)

- Un edificio: el de **oficinas** del paquete **BIM4LCA** (Nordic Innovation, CC BY-SA 4.0), con IFC de arquitectura, estructura y HVAC por separado.
  - Página: https://www.nordicsustainableconstruction.com/knowledge/2024/august/bim4lca-files
  - ARCH.zip: https://www.nordicsustainableconstruction.com/Media/638593249820446520/ARCH.zip
  - STRUCTURAL.zip: https://www.nordicsustainableconstruction.com/Media/638615141390369983/STRUCTURAL.zip
  - HVAC.zip: https://www.nordicsustainableconstruction.com/Media/638596535832776143/HVAC.zip
- Seis tipos de hallazgo: `viga_ducto` (choque), `losa_sin_pasada`, `cielo_bajo_altura`, `muro_sobre_pilar`, `vano_distinto`, `holgura_mantencion`.
- Alternativas solo de un catálogo cerrado: `subir_ducto`, `desviar_ducto`, `bajar_cielo` (aplicables y verificables) y `pasada_con_refuerzo` (solo se propone, marcada "requiere calculista").
- Precios de `data/precios_ejemplo.csv`, declarados como datos de ejemplo.
- Lectura de PDF solo sobre 2 o 3 láminas (fase 9, opcional).

## 5. Arquitectura

| Pieza | Carpeta | Tecnología | Dueño |
| --- | --- | --- | --- |
| A. Motor del gemelo | `backend/motor/` | Python 3.11+, FastAPI, IfcOpenShell, IfcClash, Supabase (Postgres) | Danilo |
| B. Agentes | `backend/agentes/` | API de Claude con herramientas (tool use) y salida JSON estricta; transcripción de audio | Paul (respaldo: Sebastián) |
| C. Canales | `web/` y `backend/canales/` | Next.js en Vercel, visor IFC web, WhatsApp (ver §8) | Gustavo |
| D. Datos, integración y demo | `data/`, `scripts/`, `docs/` | Scripts Python con IfcOpenShell | Sebastián |

Estructura del repo:

```
backend/
  app.py               # FastAPI: monta las rutas de motor, agentes y canales
  motor/               # ingesta IFC, grafo, choques, reglas, cambios, verificación, costo, BCF
  agentes/             # orquestador, redactor, intérprete de cambios, alternativas
  canales/             # webhooks de WhatsApp, envío de mensajes
web/                   # Next.js: bandeja del coordinador + visor 3D
data/
  ifc/original/        # IFC de BIM4LCA tal como se descargan (no editar)
  ifc/demo/            # copia con los seis errores plantados (rev A)
  ifc/rev_b/           # revisión B de estructura para el cambio en vivo
  precios_ejemplo.csv
  audios/              # audios de prueba del calculista
scripts/               # plantar errores, generar rev B, correr la demo de punta a punta
docs/
  ARCHITECTURE.md
  DECISIONES.md
  ERRORES_PLANTADOS.md
contrato/
  hallazgo.schema.json
  cambio.schema.json
  ejemplos/            # JSON falsos para que cada pieza avance sin esperar
```

## 6. Contrato entre piezas (es la ley)

Si alguien lo cambia, avisa en el canal del equipo y actualiza `contrato/` en el mismo commit.

```json
{
  "hallazgo": {
    "id": "H-012",
    "tipo": "viga_ducto",
    "severidad": "alta",
    "elementos": ["<GlobalId viga>", "<GlobalId ducto>"],
    "especialidades": ["estructura", "clima"],
    "piso": "N3",
    "posicion": [12.4, 3.1, 9.8],
    "evidencia": {"penetracion_m": 0.08, "captura": "H-012.png"},
    "responsable": "clima",
    "estado": "propuesto",
    "observacion": "texto redactado por el agente",
    "consulta": "RDI-007: texto de la consulta",
    "alternativas": [
      {"id": "A1", "accion": "desviar_ducto", "parametros": {"dz_m": 0.25},
       "choques_nuevos": 0, "costo_clp": 0, "requiere": "coordinador"}
    ]
  },
  "cambio": {
    "id": "C-003",
    "origen": "whatsapp_audio",
    "autor": "calculista",
    "texto": "Bajamos la viga del eje C del tercer piso a 70 cm",
    "elementos": ["<GlobalId viga>"],
    "propiedad": "altura_m",
    "valor": 0.70,
    "revision": "estructura-B",
    "hallazgos_generados": ["H-012"]
  }
}
```

Estados de un hallazgo: `propuesto` → `aprobado` | `descartado` (con `motivo`) → `enviado` → `respondido`.

Endpoints (FastAPI, todos en JSON):

| Método y ruta | Fase | Qué hace |
| --- | --- | --- |
| `GET /health` | 0 | Vivo |
| `GET /proyecto` | 0 | Elementos por especialidad y piso; URLs de los modelos livianos para el visor |
| `GET /hallazgos` | 1 | Lista de hallazgos del contrato |
| `POST /hallazgos/{id}/aprobar` y `/descartar` | 3 | Cambia estado; descartar exige `motivo` |
| `POST /cambios` | 5 | Recibe un cambio estructurado, genera la revisión y devuelve hallazgos nuevos |
| `POST /hallazgos/{id}/redactar` y `POST /hallazgos/redactar` | 3 | El agente redactor llena `observacion` y `consulta` (RDI); el lote está acotado a 25 |
| `POST /hallazgos/{id}/alternativas` | 6 | El agente propone alternativas del catálogo; el motor las verifica y costea si hay IFC |
| `POST /hallazgos/{id}/verificar` | 6 | El motor aplica una alternativa en una copia y devuelve choques nuevos |
| `GET /informe.pdf`, `GET /hallazgos.bcf` | 8 | Informe y exportación BCF |
| `GET /webhooks/whatsapp` | 4 | Verificación del webhook que hace Meta al configurarlo (`hub.challenge`) |
| `POST /webhooks/whatsapp` | 4–5 | Mensajes, audios y fotos entrantes (API de WhatsApp Business, firma `X-Hub-Signature-256` validada) |
| `POST /hallazgos/{id}/enviar` | 4 | Reenvía la consulta de un hallazgo aprobado (aprobar ya la envía) |
| `GET /whatsapp/roles` | 4 | Enlaces `wa.me` por rol para los QR |
| `GET /mensajes` | 4 | Modo de respaldo: todo lo que entró y salió por WhatsApp |
| `POST /whatsapp/simular` | 4 | Un mensaje como si lo mandara un rol, sin teléfono |
| `POST /whatsapp/recordatorios` | 5 | Recuerda a quien no acusó recibo |
| `DELETE /especialistas` | 4 | Borra teléfonos y mensajes al terminar la demo |

## 7. Fases (cada una deja el producto funcionando y presentable)

| Fase | Entregable | Lista cuando | Hora límite |
| --- | --- | --- | --- |
| 0 | Repo, contrato, API desplegada, web pública con el edificio en el visor | Cualquiera abre la URL y ve el edificio | Vie 23:00 |
| 1 | Choques entre arquitectura, estructura y clima; bandeja; clic resalta en el visor | Los errores plantados aparecen en 3D | Sáb 03:00 |
| 2 | Seis tipos de hallazgo con severidad y responsable | Los seis plantados salen arriba | Sáb 10:00 |
| 3 | Agente redactor; aprobar y descartar | Los estados se guardan | **Sáb 12:00 (integración 1)** |
| 4 | QR por rol; WhatsApp al especialista con imagen; modo de respaldo en pantalla; landing simple (§10) | Un teléfono ajeno escanea y recibe | Sáb 15:00 |
| 5 | Audio de WhatsApp → cambio → revisión → re-detección → aviso a afectados → acuse de recibo ("recibido") y recordatorio a quien no responde | El audio de la viga genera el aviso al de clima | **Sáb 18:00 (control de avance)** |
| 6 | Alternativas aplicadas en copia y verificadas; antes y después en el visor | Una alternativa queda con cero choques nuevos | Sáb 22:00 |
| 7 | Costo por alternativa | Cada alternativa muestra su costo en pesos | **Sáb 23:30 (integración 3)** |
| 8 | Bitácora de cambios (audio, foto, hora, quién pidió, quién aprobó, afectados, acuses) como respaldo para adicionales; resumen diario al jefe; descarte que se vuelve regla; informe PDF; BCF | El BCF abre en un visor BCF | Dom 03:00 |
| 9 | Lectura de 2–3 láminas PDF | Una lámina genera un hallazgo correcto | Dom 06:00 (opcional) |

- Al cerrar una fase: etiqueta `fase-N`, despliegue y un clip de 30 s.
- Si una fase pasa una hora de su límite, se congela y se presenta la anterior.
- Meta mínima para competir: fase 5. Meta para ganar: fase 7.

## 8. Notas técnicas

- **IFC:** `ifcopenshell.open()`, `ifcopenshell.util.element`, `ifcopenshell.util.placement` para mover elementos; `ifcopenshell.geom` para geometría. Choques con `ifcclash` (`pip install ifcclash`) o con `ifcopenshell.geom.tree` (`clash_intersection_many`, `clash_clearance_many`). Antes de construir encima, verifica la API contra la versión instalada.
- **Visor:** convertir los IFC una sola vez a un formato liviano (por ejemplo `.glb` con IfcConvert) y servirlo como estático; mantener el mapeo GlobalId ↔ malla para resaltar elementos.
- **Verificación de alternativas:** nunca sobre el IFC de `data/ifc/demo/`; siempre sobre una copia en memoria o en `/tmp`. Re-detectar solo elementos cercanos (caja envolvente ampliada) para que sea rápido.
- **Costo:** cantidades con `ifcopenshell.util.element.get_psets` o geometría (largo, área, volumen) × `precios_ejemplo.csv`.
- **Agentes:** modelo configurable por la variable `ANTHROPIC_MODEL`. Herramientas que llaman a los endpoints del motor. Salidas validadas contra `contrato/*.schema.json`; si no validan, reintentar una vez y si no, marcar el hallazgo como "requiere revisión".
- **WhatsApp:** construir desde cero, directo sobre la **API de la nube de WhatsApp Business (Meta)**, sin intermediario (decisión del sábado 19; antes era el sandbox de Twilio). El QR abre `wa.me` con el número del proyecto y el rol ya escrito; ese primer mensaje registra el teléfono y abre la ventana de 24 horas en la que se le puede escribir texto libre (fuera de ella Meta solo acepta plantillas aprobadas). Ojo: con el número de prueba de Meta solo reciben los teléfonos verificados de antemano (máximo 5); para jueces desconocidos hace falta un número propio registrado en la app. Siempre debe existir el **modo de respaldo** que muestra los mensajes en pantalla.
- **Demo:** la detección inicial se precalcula; en vivo solo corre el cambio por audio y la verificación.

Variables de entorno (en `.env`, nunca en el repo): `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_APP_SECRET`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_NUMERO`, `WHATSAPP_API_VERSION`, `TRANSCRIPCION_API_KEY`, `TRANSCRIPCION_URL`, `TRANSCRIPCION_MODELO`, `CAPTURAS_BASE_URL`, `API_BASE_URL`, `CORS_ORIGINS`. La web usa `API_URL` y `API_KEY` (solo servidor) en `web/.env.local`.

## 9. Cómo trabajar en este repo

- Antes de programar una tarea grande, propón un plan corto y espera el visto bueno.
- Escribe pruebas mínimas para el motor (que los seis errores plantados se detecten). Un script `scripts/demo_e2e.py` debe correr la demo completa de la fase actual.
- No agregues dependencias pesadas sin anotarlo en `docs/DECISIONES.md`.
- Si algo del contrato no calza con lo que necesitas, no lo cambies en silencio: propón el cambio.
- Responde y escribe en español.

## 10. La web: dos páginas

Misma barra de navegación en las dos: Cómo funciona · Demo · Bitácora · Equipo, y el botón "Abrir la demo".

1. **Landing `/`, para los jurados.** Secciones de una pantalla cada una: portada ("Ningún cambio se pierde" + la app real mostrando audio → choque → aviso), el dolor (una cifra grande), cómo funciona (tres pasos que aparecen al hacer scroll), por qué confiar (la IA propone, el código verifica, la persona aprueba; las cinco preguntas), demo en vivo (botón y QR de roles) y equipo.
2. **App `/app`, donde todo funciona.** Vistas: Bandeja, Visor 3D, Bitácora, Resumen del día, Jueces (QR y modo de respaldo).

Guía de diseño:
- Scroll suave con Lenis (https://lenis.dev, <5 KB): `new Lenis({ autoRaf: true, anchors: true })`. Respeta prefers-reduced-motion.
- Mostrar el producto, no describirlo (referencia: raycast.com). Animaciones de 200 a 400 ms al entrar cada sección; nada que se mueva sin razón.
- Poco texto: un título y una o dos líneas por sección; toda la landing bajo 250 palabras.
- Un fondo calmo, un color principal y un solo color de acento, usado solo para conflictos y alertas. Una tipografía sans (ej. Inter).
- Pensada para celular: los jurados escanean los QR con el teléfono.
- Referencias: https://lenis.dev, https://motion.dev/examples/js-lenis-smooth-scroll, https://www.raycast.com, https://www.saasui.design/best-saas-landing-page-inspiration

