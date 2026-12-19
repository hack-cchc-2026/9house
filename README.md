# Compatibiliza

Agente de IA que coordina un proyecto de construcción entre especialidades: lee los modelos de arquitectura, estructura y clima, detecta lo que no calza, propone soluciones verificadas en el modelo con su costo y avisa por WhatsApp solo a quien debe responder. El coordinador aprueba.

Equipo **9House** · Hack 2026 CChC · Track 01: Agentes para el desarrollo del proyecto.

## En línea

- Web: https://compatibiliza-web.vercel.app (bandeja en `/app`)
- API: https://compatibiliza-api.vercel.app (`/health`, `/hallazgos`, `/eventos`, documentación en `/docs`)
- Base de datos: Supabase `compatibiliza` (ref `ewrocwjbxuhdgliivudx`)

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
- Librerías: IfcOpenShell e IfcClash (LGPL-3.0), FastAPI, Next.js.

## Trabajo previo

No traemos trabajo previo: todo el código se escribió durante La Hack (18 al 20 de diciembre de 2026).
