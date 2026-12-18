# Compatibiliza

Agente de IA que coordina un proyecto de construcción entre especialidades: lee los modelos de arquitectura, estructura y clima, detecta lo que no calza, propone soluciones verificadas en el modelo con su costo y avisa por WhatsApp solo a quien debe responder. El coordinador aprueba.

Equipo **9House** · Hack 2026 CChC · Track 01: Agentes para el desarrollo del proyecto.

## Cómo correrlo

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
python scripts/descargar_datos.py      # baja los IFC de BIM4LCA
python scripts/inspeccionar.py         # qué trae cada modelo
python scripts/validar_contrato.py     # valida los ejemplos del contrato
uvicorn backend.app:app --reload       # API en http://localhost:8000
```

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
