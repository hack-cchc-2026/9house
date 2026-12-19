"""API de Compatibiliza.

Hallazgos desde Supabase (o en memoria si no hay llaves). La detección
pesada corre offline (scripts/detectar.py) y deja data/hallazgos.json y
data/proyecto.json; el repo los carga al sembrar o al partir. Cada acción
queda en la bitácora de eventos.
"""
import json
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

load_dotenv()

from backend.db import crear_repo  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data"
ORDEN_SEVERIDAD = {"alta": 0, "media": 1, "baja": 2}
ORIGENES_WEB = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]

app = FastAPI(title="Compatibiliza", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=ORIGENES_WEB, allow_methods=["*"], allow_headers=["*"])
repo = crear_repo()

API_KEY = os.getenv("API_KEY", "")


def exigir_llave(x_api_key: str = Header(default="")) -> None:
    """Protege los endpoints que cambian estado cuando API_KEY está definida.

    Sin API_KEY (desarrollo local, pruebas) todo queda abierto.
    ponytail: una llave compartida basta para la demo; identidad real (JWT
    de Supabase por rol) cuando haya más de un coordinador.
    """
    if API_KEY and not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(401, "Falta o no calza X-Api-Key")


class Descarte(BaseModel):
    motivo: str = Field(min_length=1, max_length=1000)

    @field_validator("motivo")
    @classmethod
    def sin_espacios_vacios(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Descartar exige un motivo")
        return v


@app.get("/health")
def health():
    return {"ok": True, "fase": 1, "datos": repo.modo}


@app.get("/proyecto")
def proyecto():
    real = DATOS / "proyecto.json"
    if real.exists():
        return json.loads(real.read_text(encoding="utf-8"))
    return {"nombre": "BIM4LCA oficinas", "especialidades": ["arquitectura", "estructura", "clima"], "modelos": []}


@app.get("/hallazgos")
def hallazgos():
    return sorted(repo.listar_hallazgos(), key=lambda h: (ORDEN_SEVERIDAD[h["severidad"]], h["id"]))


@app.post("/hallazgos/{hid}/aprobar", dependencies=[Depends(exigir_llave)])
def aprobar(hid: str):
    h = repo.actualizar_hallazgo(hid, {"estado": "aprobado"}) or _404(hid)
    repo.registrar_evento("hallazgo_aprobado", "coordinador", hid)
    return h


@app.post("/hallazgos/{hid}/descartar", dependencies=[Depends(exigir_llave)])
def descartar(hid: str, body: Descarte):
    h = repo.actualizar_hallazgo(hid, {"estado": "descartado", "motivo": body.motivo}) or _404(hid)
    repo.registrar_evento("hallazgo_descartado", "coordinador", hid, {"motivo": body.motivo})
    return h


@app.get("/eventos", dependencies=[Depends(exigir_llave)])
def eventos(limite: int = 50):
    return repo.listar_eventos(min(max(limite, 1), 200))


def _404(hid: str):
    raise HTTPException(404, f"No existe el hallazgo {hid}")
