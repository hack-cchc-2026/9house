"""API de Compatibiliza.

Fase 0: hallazgos desde Supabase (o desde memoria con los ejemplos del contrato
si no hay llaves). Cada acción queda en la bitácora de eventos.
"""
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

load_dotenv()

from backend.db import crear_repo  # noqa: E402

ORDEN_SEVERIDAD = {"alta": 0, "media": 1, "baja": 2}
ORIGENES_WEB = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]

app = FastAPI(title="Compatibiliza", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=ORIGENES_WEB, allow_methods=["*"], allow_headers=["*"])
repo = crear_repo()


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
    return {"ok": True, "fase": 0, "datos": repo.modo}


@app.get("/proyecto")
def proyecto():
    # TODO fase 0 (Danilo): elementos por especialidad y piso, URLs de los .glb.
    return {"nombre": "BIM4LCA oficinas", "especialidades": ["arquitectura", "estructura", "clima"], "modelos": []}


@app.get("/hallazgos")
def hallazgos():
    return sorted(repo.listar_hallazgos(), key=lambda h: (ORDEN_SEVERIDAD[h["severidad"]], h["id"]))


@app.post("/hallazgos/{hid}/aprobar")
def aprobar(hid: str):
    h = repo.actualizar_hallazgo(hid, {"estado": "aprobado"}) or _404(hid)
    repo.registrar_evento("hallazgo_aprobado", "coordinador", hid)
    return h


@app.post("/hallazgos/{hid}/descartar")
def descartar(hid: str, body: Descarte):
    h = repo.actualizar_hallazgo(hid, {"estado": "descartado", "motivo": body.motivo}) or _404(hid)
    repo.registrar_evento("hallazgo_descartado", "coordinador", hid, {"motivo": body.motivo})
    return h


@app.get("/eventos")
def eventos(limite: int = 50):
    return repo.listar_eventos(min(max(limite, 1), 200))


def _404(hid: str):
    raise HTTPException(404, f"No existe el hallazgo {hid}")
