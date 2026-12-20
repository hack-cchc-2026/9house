# Compatibiliza

Agente de IA que coordina un proyecto de construcción entre especialidades: lee los modelos de arquitectura, estructura y clima, detecta lo que no calza, propone soluciones verificadas en el modelo con su costo y avisa por WhatsApp solo a quien debe responder. El coordinador aprueba.

Equipo **9House** · Hack 2026 CChC · Track 01: Agentes para el desarrollo del proyecto.

## En línea

- Web: https://compatibiliza-web.vercel.app (landing en `/`, la app en `/app`, bitácora en `/app/bitacora`, QR y mensajes en vivo en `/app/jueces`)
- Motor con los IFC (Railway, Docker): https://motor-production-c4dcf2de.up.railway.app (`/health`, documentación en `/docs`)
- API de lectura (Vercel): https://compatibiliza-api.vercel.app
- Base de datos: Supabase `compatibiliza` (ref `ewrocwjbxuhdgliivudx`)
- WhatsApp: API de la nube de WhatsApp Business (Meta), sin intermediario

## Qué funciona (fases 0 a 9)

| Fase | Qué se puede ver |
| --- | --- |
| 1-2 | Choques y reglas entre arquitectura, estructura y clima de un edificio real (BIM4LCA): seis tipos de hallazgo con severidad y responsable |
| 3 | El agente redacta la observación y la consulta (RDI); el coordinador aprueba o descarta con motivo |
| 4 | QR por rol: el especialista se registra con un mensaje de WhatsApp; modo de respaldo con todos los mensajes en pantalla |
| 5 | Un audio de WhatsApp se transcribe, el agente lo interpreta, el motor aplica el cambio en una copia, re-detecta y avisa solo a los afectados; acuse "recibido" y recordatorios |
| 6-7 | Alternativas del catálogo verificadas por el motor en una copia del modelo, con choques nuevos y costo en pesos |
| 8 | Bitácora de cambios como respaldo para adicionales, resumen diario al jefe, descarte que se vuelve regla, informe PDF y BCF |
| 9 | Lectura de láminas PDF: la IA transcribe el cuadro de vanos y el motor lo compara con el modelo |

Visor 3D en la bandeja: muestra el choque en naranja y, si nació de un cambio, la viga con su alto nuevo.

Guion de la demo: [`docs/GUION_DEMO.md`](docs/GUION_DEMO.md). Decisiones técnicas y por qué: [`docs/DECISIONES.md`](docs/DECISIONES.md).

## Equipo

Sebastián Vargas (datos, integración y demo), Danilo Naranjo (motor del gemelo), Paul Núñez (agentes y datos) y Gustavo Inostroza (web y WhatsApp).

## Cómo correrlo

Pasos completos para el equipo en [`docs/SETUP_EQUIPO.md`](docs/SETUP_EQUIPO.md).

```bash
cp .env.example .env          # completar con las llaves (se pasan por privado)
make instalar                 # .venv con Python 3.11 + dependencias + web
make test                     # pruebas de la API
make api                      # API en http://localhost:8000
make web                      # web en http://localhost:3000 (otra terminal)
make datos                    # baja e inspecciona los IFC de BIM4LCA
```

Sin llaves de Supabase la API funciona igual, en memoria con los ejemplos del contrato.

## Estructura

- `backend/motor/`: ingesta IFC, choques, reglas, cambios, verificación, costo, BCF.
- `backend/agentes/`: agentes con la API de Claude.
- `backend/canales/`: WhatsApp.
- `web/`: bandeja del coordinador y visor 3D (Next.js).
- `contrato/`: esquemas JSON compartidos y ejemplos.
- `scripts/`: datos, errores plantados y demo de punta a punta.
- `docs/`: arquitectura, decisiones y errores plantados.

El contexto completo para desarrollar está en `CLAUDE.md`.

## Datos y licencias

- Modelos BIM4LCA © 2024 Nordic Innovation, licencia [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Fuente: https://www.nordicsustainableconstruction.com/knowledge/2024/august/bim4lca-files. Nuestra copia con errores plantados (`data/ifc/demo/`) es una obra derivada bajo la misma licencia.
- `data/precios_ejemplo.csv`: precios ficticios elaborados por el equipo para la demo. No son precios de mercado.
- Librerías: IfcOpenShell e IfcClash (LGPL-3.0), FastAPI, Next.js, three.js (MIT).

## Trabajo previo

No traemos trabajo previo: todo el código se escribió durante La Hack (18 al 20 de diciembre de 2026).
