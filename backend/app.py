"""API de Compatibiliza.

Sirve los hallazgos reales de data/hallazgos.json (los escribe
scripts/detectar.py). Si aún no existen, usa los ejemplos del contrato
para que la web y los agentes avancen igual.
"""
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLOS = RAIZ / "contrato" / "ejemplos"
DATOS = RAIZ / "data"

app = FastAPI(title="Compatibiliza", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def _hallazgos_iniciales() -> dict[str, dict]:
    reales = DATOS / "hallazgos.json"
    if reales.exists():
        return {h["id"]: h for h in json.loads(reales.read_text(encoding="utf-8"))}
    return {h["id"]: h for h in
            (json.loads(f.read_text(encoding="utf-8"))
             for f in sorted(EJEMPLOS.glob("hallazgo_*.json")))}


# Estado en memoria; los cambios de estado se pierden al reiniciar.
# ponytail: JSON en disco en vez de Supabase; Postgres cuando haya más de un proceso.
HALLAZGOS = _hallazgos_iniciales()


class Descarte(BaseModel):
    motivo: str


@app.get("/health")
def health():
    return {"ok": True, "fase": 1}


@app.get("/proyecto")
def proyecto():
    real = DATOS / "proyecto.json"
    if real.exists():
        return json.loads(real.read_text(encoding="utf-8"))
    return {"nombre": "BIM4LCA oficinas", "especialidades": ["arquitectura", "estructura", "clima"], "modelos": []}


@app.get("/hallazgos")
def hallazgos():
    orden = {"alta": 0, "media": 1, "baja": 2}
    return sorted(HALLAZGOS.values(), key=lambda h: (orden[h["severidad"]], h["id"]))


@app.post("/hallazgos/{hid}/aprobar")
def aprobar(hid: str):
    h = HALLAZGOS.get(hid) or _404(hid)
    h["estado"] = "aprobado"
    return h


@app.post("/hallazgos/{hid}/descartar")
def descartar(hid: str, body: Descarte):
    h = HALLAZGOS.get(hid) or _404(hid)
    if not body.motivo.strip():
        raise HTTPException(422, "Descartar exige un motivo")
    h["estado"], h["motivo"] = "descartado", body.motivo
    return h


def _404(hid: str):
    raise HTTPException(404, f"No existe el hallazgo {hid}")
