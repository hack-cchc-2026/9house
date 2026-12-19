"""La demo completa de punta a punta, contra la API en memoria.

    .venv/bin/python scripts/demo_e2e.py            # en memoria, no ensucia nada
    .venv/bin/python scripts/demo_e2e.py --real     # con el .env (Supabase real)

Recorre lo que el jurado ve: bandeja → aprobar/descartar → cambio por
WhatsApp → re-detección → alternativas verificadas con costo → informe y BCF.
Necesita los IFC en data/ifc.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

parser = argparse.ArgumentParser()
parser.add_argument("--real", action="store_true", help="usa el .env (Supabase real)")
args = parser.parse_args()
if not args.real:
    os.environ["SUPABASE_URL"] = ""
    os.environ["SUPABASE_SERVICE_KEY"] = ""
    os.environ["API_KEY"] = ""

from fastapi.testclient import TestClient  # noqa: E402

from backend.app import app  # noqa: E402

c = TestClient(app)
if os.getenv("API_KEY"):  # en modo --real los POST llevan la llave
    c.headers.update({"X-Api-Key": os.environ["API_KEY"]})
paso = 0


def ok(texto: str):
    global paso
    paso += 1
    print(f"  ✓ {paso}. {texto}")


print("Demo Compatibiliza — ningún cambio se pierde\n")

salud = c.get("/health").json()
ok(f"API viva (datos en {salud['datos']})")

proyecto = c.get("/proyecto").json()
ok(f"Proyecto cargado: {len(proyecto.get('modelos', []))} modelos para el visor")

hallazgos = c.get("/hallazgos").json()
por_tipo = {}
for h in hallazgos:
    por_tipo[h["tipo"]] = por_tipo.get(h["tipo"], 0) + 1
ok(f"Bandeja: {len(hallazgos)} hallazgos · " +
   " · ".join(f"{t}: {n}" for t, n in sorted(por_tipo.items(), key=lambda x: -x[1])))

# Fases 3 y 6: los agentes dejan el hallazgo listo antes de que el coordinador decida
primero = hallazgos[0]["id"]
redactado = c.post(f"/hallazgos/{primero}/redactar").json()
assert redactado.get("consulta") and redactado.get("observacion"), "El redactor no dejó la consulta"
ok(f"Agente redactor: {redactado['consulta'][:110]}…")
propuestas = c.post(f"/hallazgos/{primero}/alternativas").json().get("alternativas", [])
assert propuestas, "El agente no propuso alternativas del catálogo"
ok("Agente de alternativas: " + " · ".join(
    f"{a['accion']} ({a['requiere']})" for a in propuestas))

# Fase 3: el coordinador decide
c.post(f"/hallazgos/{primero}/aprobar")
segundo = hallazgos[1]["id"]
c.post(f"/hallazgos/{segundo}/descartar", json={"motivo": "Demo: ducto fuera de servicio"})
ok(f"Coordinador: {primero} aprobado, {segundo} descartado con motivo")

# Fase 5: llega el cambio por WhatsApp (ya interpretado por el agente)
from backend.motor import cambios as motor_cambios  # noqa: E402
from backend.motor import ingesta  # noqa: E402

holgura = min((h for h in hallazgos if h["tipo"] == "holgura_mantencion"),
              key=lambda h: h["evidencia"]["distancia_m"])
viga = holgura["elementos"][0]
est = ingesta.cargar()["estructura"]
alto = motor_cambios.alto_seccion(est, est.by_guid(viga))
valor = round(alto + holgura["evidencia"]["distancia_m"] + 0.05, 2)

t0 = time.time()
r = c.post("/cambios", json={
    "origen": "whatsapp_audio", "autor": "estructura",
    "texto": f"Aumentamos la viga del piso {holgura['piso']} a {valor} m de alto",
    "elementos": [viga], "propiedad": "altura_m", "valor": valor,
    "revision": "estructura-B"})
d = r.json()
ok(f"Cambio {d['cambio']['id']} aplicado en revisión B ({time.time()-t0:.0f} s): "
   f"{len(d['hallazgos'])} choques nuevos, avisar a {', '.join(d['afectados'])}")

# Fases 4 y 5: el aviso sale solo a los afectados (en memoria: modo de respaldo)
avisos = [m for m in c.get("/mensajes").json() if m["cambio_id"] == d["cambio"]["id"]]
ok(f"WhatsApp ({salud.get('whatsapp', 'respaldo')}): {len(avisos)} aviso(s) del cambio, "
   f"solo a {', '.join(sorted({m['rol'] for m in avisos})) or 'nadie'}")

# Fases 6 y 7: alternativas verificadas con costo
nuevo = d["hallazgos"][0]["id"]
for accion in ("desviar_ducto", "subir_ducto"):
    t0 = time.time()
    v = c.post(f"/hallazgos/{nuevo}/verificar", json={"accion": accion}).json()
    ok(f"{accion} sobre {nuevo} ({time.time()-t0:.0f} s): dz {v['parametros']['dz_m']} m, "
       f"{'resuelve' if v['resuelve'] else 'NO resuelve'}, "
       f"{v['choques_nuevos']} choques nuevos, ${v['costo']['costo_clp']:,.0f} CLP".replace(",", "."))

# Fase 8: el respaldo
salida = RAIZ / "data" / "revisiones"
salida.mkdir(parents=True, exist_ok=True)
pdf = c.get("/informe.pdf").content
(salida / "informe_demo.pdf").write_bytes(pdf)
bcf = c.get("/hallazgos.bcf?limite=20").content
(salida / "hallazgos_demo.bcf").write_bytes(bcf)
eventos = c.get("/eventos").json()
ok(f"Informe PDF ({len(pdf)//1024} KB) y BCF ({len(bcf)//1024} KB) en data/revisiones/")
ok(f"Bitácora: {len(eventos)} eventos recientes, el último: {eventos[0]['tipo']}")

print(f"\nDemo completa: {paso} pasos sin errores.")
