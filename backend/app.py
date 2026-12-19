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


_ESQUEMA_CAMBIO = None


def exigir_ifc() -> None:
    if not (DATOS / "ifc").exists() or not any((DATOS / "ifc").rglob("*.ifc")):
        raise HTTPException(503, "Este despliegue no tiene los IFC: la geometría corre en la API con modelos")


@app.post("/cambios", dependencies=[Depends(exigir_llave)])
def recibir_cambio(cambio: dict):
    """Aplica un cambio del contrato en una copia del modelo y devuelve
    los hallazgos nuevos. La geometría corre donde estén los IFC."""
    global _ESQUEMA_CAMBIO
    if _ESQUEMA_CAMBIO is None:
        from jsonschema import Draft202012Validator
        _ESQUEMA_CAMBIO = Draft202012Validator(json.loads(
            (RAIZ / "contrato" / "cambio.schema.json").read_text(encoding="utf-8")))
    # El id lo pone siempre el servidor: uno del cliente podría pisar un
    # cambio ya guardado. ponytail: dos POST simultáneos podrían chocar de
    # id; con un coordinador aprobando de a uno, no pasa.
    cambio["id"] = f"C-{repo.contar_cambios() + 1:03d}"
    errores = [e.message for e in _ESQUEMA_CAMBIO.iter_errors(cambio)]
    if errores:
        raise HTTPException(422, f"El cambio no cumple el contrato: {errores[0]}")

    exigir_ifc()

    from backend.motor import cambios as motor_cambios  # import pesado, solo aquí
    try:
        nuevos, copia = motor_cambios.aplicar(cambio)
    except (ValueError, LookupError) as e:
        raise HTTPException(422, str(e))

    # Ids que siguen a los existentes
    base = max((int(h["id"][2:]) for h in repo.listar_hallazgos()), default=0)
    for i, h in enumerate(nuevos, 1):
        h["id"] = f"H-{base + i:03d}"
    cambio["hallazgos_generados"] = [h["id"] for h in nuevos]

    repo.insertar_hallazgos(nuevos)
    repo.guardar_cambio(cambio)
    repo.registrar_evento("cambio_aplicado", cambio["autor"], None,
                          {"cambio_id": cambio["id"], "revision": cambio.get("revision"),
                           "hallazgos_nuevos": len(nuevos), "copia": copia})
    afectados = sorted({h["responsable"] for h in nuevos})
    return {"cambio": cambio, "hallazgos": nuevos, "afectados": afectados}


@app.get("/hallazgos.bcf")
def exportar_bcf(limite: int = 100):
    """Los hallazgos activos como BCF 2.1, listos para cualquier visor BCF."""
    from fastapi import Response

    from backend.motor import bcf
    activos = [h for h in repo.listar_hallazgos() if h["estado"] != "descartado"]
    activos.sort(key=lambda h: int(h["id"][2:]))  # H-001… ya ordena por prioridad
    contenido = bcf.exportar(activos[:min(max(limite, 1), 500)])
    return Response(contenido, media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="hallazgos.bcf"'})


@app.get("/informe.pdf", dependencies=[Depends(exigir_llave)])  # trae la bitácora, misma llave que /eventos
def informe_pdf():
    """Informe ejecutivo: resumen, prioridades con su mejor alternativa y bitácora."""
    from fastapi import Response

    from backend.motor import informe
    hallazgos = sorted(repo.listar_hallazgos(), key=lambda h: int(h["id"][2:]))
    contenido = informe.generar("BIM4LCA oficinas", hallazgos, repo.listar_eventos(12))
    return Response(contenido, media_type="application/pdf",
                    headers={"Content-Disposition": 'inline; filename="informe.pdf"'})


@app.get("/precios")
def listar_precios():
    """La tabla de precios unitarios (datos de ejemplo), para que el agente
    ponga costo a lo que no se verifica (pasada_con_refuerzo) y la web la muestre."""
    from backend.motor import costos
    return list(costos.precios().values())


@app.post("/hallazgos/{hid}/verificar", dependencies=[Depends(exigir_llave)])
def verificar_alternativa(hid: str, alternativa: dict):
    """El motor aplica la alternativa en una copia y devuelve si resuelve el
    choque original y los choques nuevos; guarda el resultado en el hallazgo."""
    hallazgo = repo.obtener_hallazgo(hid)
    if hallazgo is None:
        raise HTTPException(404, f"No existe el hallazgo {hid}")
    if "accion" not in alternativa:
        raise HTTPException(422, "La alternativa necesita 'accion' (y 'parametros')")
    exigir_ifc()

    from backend.motor import costos, verificacion  # import pesado, solo aquí
    try:
        resultado = verificacion.verificar(hallazgo, alternativa)
        resultado["costo"] = costos.costo_alternativa(
            alternativa["accion"], resultado["elemento"])
    except (ValueError, LookupError) as e:
        raise HTTPException(422, str(e))

    # El resultado queda en la alternativa del hallazgo (por id, o por acción)
    alternativas = list(hallazgo.get("alternativas") or [])
    clave = alternativa.get("id")
    # Solo campos del servidor: los parámetros son los que el motor usó de
    # verdad (dz calculado incluido) y "requiere" lo fija el catálogo (las
    # acciones verificables son todas de coordinador), no el cliente.
    verificada = {"accion": resultado["accion"],
                  "parametros": resultado["parametros"],
                  "requiere": "coordinador",
                  "choques_nuevos": resultado["choques_nuevos"],
                  "resuelve": resultado["resuelve"],
                  "costo_clp": resultado["costo"]["costo_clp"]}
    idx = next((i for i, a in enumerate(alternativas)
                if a.get("id") == clave or (not clave and a.get("accion") == alternativa["accion"])),
               None)
    if idx is None:
        alternativas.append({**verificada, "id": clave or f"A{len(alternativas) + 1}"})
    else:  # re-verificación: actualiza en el lugar sin renombrar el id
        alternativas[idx] = {**alternativas[idx], **verificada, "id": alternativas[idx]["id"]}
    repo.actualizar_hallazgo(hid, {"alternativas": alternativas})
    repo.registrar_evento("alternativa_verificada", "motor", hid,
                          {"accion": alternativa["accion"],
                           "resuelve": resultado["resuelve"],
                           "choques_nuevos": resultado["choques_nuevos"]})
    return resultado


def _404(hid: str):
    raise HTTPException(404, f"No existe el hallazgo {hid}")
