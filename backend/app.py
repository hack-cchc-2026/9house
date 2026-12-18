"""API de Compatibiliza.

Fase 0: devuelve los ejemplos del contrato para que la web y los agentes
avancen sin esperar al motor. Cada pieza reemplaza su parte por la real.
"""
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLOS = RAIZ / "contrato" / "ejemplos"

app = FastAPI(title="Compatibiliza", version="0.0.1")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def _hallazgos_ejemplo() -> dict[str, dict]:
    out = {}
    for f in sorted(EJEMPLOS.glob("hallazgo_*.json")):
        h = json.loads(f.read_text(encoding="utf-8"))
        out[h["id"]] = h
    return out


# Estado en memoria mientras no exista Supabase (fase 1).
HALLAZGOS = _hallazgos_ejemplo()


class Descarte(BaseModel):
    motivo: str


@app.get("/health")
def health():
    return {"ok": True, "fase": 0}


@app.get("/proyecto")
def proyecto():
    # TODO fase 0 (Danilo): elementos por especialidad y piso, URLs de los .glb.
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
