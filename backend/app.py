"""API de Compatibiliza.

Hallazgos desde Supabase (o en memoria si no hay llaves). La detección
pesada corre offline (scripts/detectar.py) y deja data/hallazgos.json y
data/proyecto.json; el repo los carga al sembrar o al partir. Cada acción
queda en la bitácora de eventos.
"""
import json
import logging
import os
import secrets
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

load_dotenv()

from backend.canales import servicio, whatsapp  # noqa: E402
from backend.db import crear_repo  # noqa: E402

log = logging.getLogger("compatibiliza.api")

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
    return {"ok": True, "fase": 9, "datos": repo.modo, "whatsapp": canal.modo}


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
    """Aprobar es lo único que hace el coordinador: la consulta sale sola al
    responsable por WhatsApp y, si WhatsApp la entrega, el hallazgo pasa a
    'enviado'. Sin WhatsApp queda 'aprobado' y el mensaje se ve en pantalla."""
    h = repo.actualizar_hallazgo(hid, {"estado": "aprobado"}) or _404(hid)
    repo.registrar_evento("hallazgo_aprobado", "coordinador", hid)
    try:
        h, _ = canal.enviar_consulta(h)
    except Exception as e:  # la aprobación ya quedó guardada: el envío se reintenta con /enviar
        log.warning("No se pudo enviar la consulta de %s: %s", hid, type(e).__name__)
    return h


@app.post("/hallazgos/{hid}/enviar", dependencies=[Depends(exigir_llave)])
def enviar(hid: str):
    """Reenvía la consulta de un hallazgo ya aprobado (por si falló el envío)."""
    h = repo.obtener_hallazgo(hid) or _404(hid)
    if h["estado"] not in ("aprobado", "enviado"):
        raise HTTPException(409, f"{hid} está {h['estado']}: nada sale sin la aprobación del coordinador")
    h, mensajes = canal.enviar_consulta(h)
    return {"hallazgo": h, "mensajes": [servicio.vista(m) for m in mensajes]}


@app.post("/hallazgos/{hid}/descartar", dependencies=[Depends(exigir_llave)])
def descartar(hid: str, body: Descarte):
    h = repo.actualizar_hallazgo(hid, {"estado": "descartado", "motivo": body.motivo}) or _404(hid)
    repo.registrar_evento("hallazgo_descartado", "coordinador", hid, {"motivo": body.motivo})
    return h


@app.get("/eventos", dependencies=[Depends(exigir_llave)])
def eventos(limite: int = 50):
    return repo.listar_eventos(min(max(limite, 1), 200))


@app.get("/bitacora", dependencies=[Depends(exigir_llave)])
def ver_bitacora(limite: int = 20):
    """Cada cambio con quién lo pidió, a quién se avisó, quién acusó recibo y
    qué aprobó el coordinador: el respaldo para cobrar un adicional."""
    from backend import bitacora
    return bitacora.armar(repo.listar_cambios(min(max(limite, 1), 50)), repo.listar_eventos(200))


_ESQUEMA_CAMBIO = None


def exigir_ifc() -> None:
    if not (DATOS / "ifc").exists() or not any((DATOS / "ifc").rglob("*.ifc")):
        raise HTTPException(503, "Este despliegue no tiene los IFC: la geometría corre en la API con modelos")


def aplicar_cambio(cambio: dict) -> dict:
    """Aplica un cambio del contrato en una copia del modelo, guarda los
    hallazgos nuevos y avisa a los afectados. Es el único camino de un
    cambio, venga de la web o de WhatsApp."""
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
                           "hallazgos_nuevos": len(nuevos), "copia": copia},
                          cambio_id=cambio["id"])
    afectados = sorted({h["responsable"] for h in nuevos})
    try:
        canal.avisar_afectados(cambio, nuevos)
    except Exception as e:  # el aviso no puede botar un cambio ya guardado
        log.warning("No se pudo avisar a los afectados de %s: %s", cambio["id"], type(e).__name__)
    return {"cambio": cambio, "hallazgos": nuevos, "afectados": afectados}


@app.post("/cambios", dependencies=[Depends(exigir_llave)])
def recibir_cambio(cambio: dict):
    """Aplica un cambio del contrato en una copia del modelo y devuelve
    los hallazgos nuevos. La geometría corre donde estén los IFC."""
    return aplicar_cambio(cambio)


canal = servicio.Canal(repo, aplicar_cambio)


# --------------------------------------------------------------------- WhatsApp

@app.get("/webhooks/whatsapp")
def verificar_webhook(request: Request):
    """Meta llama una vez al configurar el webhook: si el token es el nuestro
    (WHATSAPP_VERIFY_TOKEN) hay que devolverle el reto tal cual."""
    q = request.query_params
    reto = whatsapp.desafio(q.get("hub.mode", ""), q.get("hub.verify_token", ""), q.get("hub.challenge", ""))
    if reto is None:
        raise HTTPException(403, "Token de verificación inválido")
    return Response(reto, media_type="text/plain")


@app.post("/webhooks/whatsapp")
async def webhook_whatsapp(request: Request, tareas: BackgroundTasks):
    """Notificaciones de la API de WhatsApp Business (texto, audio o foto).
    Responde 200 al tiro (si no, Meta reintenta) y procesa después:
    transcribir, interpretar y correr el motor toma su tiempo. La respuesta
    al especialista sale por la Graph API, no en este HTTP."""
    cuerpo = await request.body()
    secreto = os.getenv("WHATSAPP_APP_SECRET", "")
    if secreto:
        if not whatsapp.firma_valida(cuerpo, request.headers.get("x-hub-signature-256", ""), secreto):
            raise HTTPException(403, "Firma de Meta inválida")
    else:  # sin la app de Meta (desarrollo): la misma llave que el resto de la API
        exigir_llave(request.headers.get("x-api-key", ""))
    try:
        carga = json.loads(cuerpo)
    except ValueError:
        carga = None
    if not isinstance(carga, dict):
        raise HTTPException(422, "Se esperaba el JSON de una notificación de WhatsApp")
    entrantes = whatsapp.mensajes_del_webhook(carga)
    for mensaje in entrantes:
        tareas.add_task(_procesar_entrante, mensaje)
    return {"ok": True, "mensajes": len(entrantes)}


def _procesar_entrante(datos: dict) -> None:
    try:
        canal.recibir(datos)
    except Exception:  # corre fuera del request: que quede en el log, sin teléfono
        log.exception("Falló el procesamiento de un mensaje de WhatsApp")


class Simulado(BaseModel):
    rol: Literal["arquitectura", "estructura", "clima", "coordinador"]
    texto: str = Field(min_length=1, max_length=4096)


@app.post("/whatsapp/simular", dependencies=[Depends(exigir_llave)])
def simular_mensaje(body: Simulado):
    """Modo de respaldo: un mensaje como si lo mandara el especialista de
    ese rol, sin teléfono. Pasa por el mismo camino que el webhook y
    devuelve lo que el agente respondió."""
    telefono = f"{servicio.SIMULADO}{body.rol}"
    if repo.especialista_por_telefono(telefono) is None:
        repo.registrar_especialista(body.rol, telefono, "Simulado")
    respuestas = canal.recibir({"de": telefono, "tipo": "texto", "texto": body.texto})
    return {"respuestas": [servicio.vista(m) for m in respuestas]}


@app.get("/mensajes", dependencies=[Depends(exigir_llave)])
def mensajes(limite: int = 100):
    """Todo lo que entró y salió por WhatsApp, lo más nuevo primero. Es el
    modo de respaldo: si WhatsApp falla en la demo, se muestra esto."""
    return [servicio.vista(m) for m in repo.listar_mensajes(min(max(limite, 1), 500))]


@app.get("/whatsapp/roles")
def roles_whatsapp():
    """Enlaces wa.me por rol para los QR, y cuántos teléfonos hay por rol."""
    datos = whatsapp.enlaces_por_rol()
    conteo: dict[str, int] = {}
    for e in repo.listar_especialistas():
        conteo[e["rol"]] = conteo.get(e["rol"], 0) + 1
    return {**datos, "roles": [{**r, "registrados": conteo.get(r["rol"], 0)} for r in datos["roles"]]}


@app.post("/whatsapp/recordatorios", dependencies=[Depends(exigir_llave)])
def recordatorios(minutos: int = 30):
    """Recuerda (una vez) a quien no acusó recibo en `minutos`. Lo llama la
    web o un cron; no hay un proceso de fondo que mantener."""
    return {"enviados": [servicio.vista(m) for m in canal.recordar(min(max(minutos, 0), 24 * 60))]}


@app.post("/whatsapp/resumen", dependencies=[Depends(exigir_llave)])
def resumen_diario():
    """El resumen del día al coordinador ('resumen diario al jefe', fase 8).
    Lo llama la web o un cron; el texto es determinista, sin agente."""
    texto, mensajes = canal.resumen_diario()
    return {"texto": texto, "mensajes": [servicio.vista(m) for m in mensajes]}


@app.delete("/especialistas", dependencies=[Depends(exigir_llave)])
def borrar_especialistas():
    """Borra teléfonos y mensajes: los datos de los jueces no sobreviven a la demo."""
    borrados = repo.borrar_datos_personales()
    repo.registrar_evento("datos_personales_borrados", "coordinador", detalle={"especialistas": borrados})
    return {"borrados": borrados}


# ----------------------------------------------------------------------- Agentes

class Lote(BaseModel):
    ids: list[str] | None = Field(default=None, max_length=25)
    limite: int = Field(default=10, ge=1, le=25)


def _redactar(h: dict, forzar: bool = False) -> dict:
    """Redacta y guarda. Idempotente: lo ya redactado se devuelve tal cual,
    así repetir el pedido no gasta ni pisa un texto ya revisado."""
    if h.get("observacion") and h.get("consulta") and not forzar:
        return h
    from backend.agentes import redactor
    textos, origen = redactor.redactar(h)
    # actualizar_hallazgo relee la fila y mezcla solo estos campos: una
    # aprobación hecha mientras el modelo escribía no se pierde.
    nuevo = repo.actualizar_hallazgo(h["id"], textos) or _404(h["id"])
    repo.registrar_evento("hallazgo_redactado", "agente", h["id"],
                          {"origen": origen, "requiere_revision": textos["requiere_revision"]})
    return nuevo


@app.post("/hallazgos/redactar", dependencies=[Depends(exigir_llave)])
def redactar_lote(body: Lote):
    """Redacta un lote acotado: los `ids` pedidos o, sin ellos, los `limite`
    primeros sin redactar por prioridad. Nunca los mil de una vez."""
    todos = hallazgos()
    if body.ids:
        pedidos = set(body.ids)
        elegidos = [h for h in todos if h["id"] in pedidos]
    else:
        elegidos = [h for h in todos if h["estado"] == "propuesto" and not h.get("consulta")][:body.limite]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as grupo:  # tope de llamadas simultáneas al modelo
        return {"redactados": list(grupo.map(_redactar, elegidos))}


@app.post("/hallazgos/{hid}/redactar", dependencies=[Depends(exigir_llave)])
def redactar_hallazgo(hid: str, forzar: bool = False):
    """El agente redactor escribe la observación y la consulta (RDI)."""
    return _redactar(repo.obtener_hallazgo(hid) or _404(hid), forzar)


@app.post("/hallazgos/{hid}/alternativas", dependencies=[Depends(exigir_llave)])
def proponer_alternativas(hid: str, forzar: bool = False):
    """El agente propone alternativas del catálogo cerrado; el motor verifica
    y costea las aplicables si este despliegue tiene los IFC. Lo que toca
    estructura queda como propuesta para el calculista, con su precio unitario."""
    h = repo.obtener_hallazgo(hid) or _404(hid)
    if h.get("alternativas") and not forzar:
        return h
    from backend.agentes import alternativas as agente
    from backend.motor import costos
    propuestas, origen = agente.proponer(h)
    for alt in propuestas:
        if not agente.CATALOGO[alt["accion"]][1]:  # no verificable: solo precio de lista
            alt["costo_clp"] = costos.costo_alternativa(alt["accion"])["costo_clp"]
    repo.actualizar_hallazgo(hid, {"alternativas": propuestas})
    repo.registrar_evento("alternativas_propuestas", "agente", hid,
                          {"origen": origen, "acciones": [a["accion"] for a in propuestas]})

    hay_ifc = (DATOS / "ifc").exists() and any((DATOS / "ifc").rglob("*.ifc"))
    for alt in propuestas if hay_ifc else []:
        if agente.CATALOGO[alt["accion"]][1]:
            try:  # una que falla no bota a las demás: queda sin verificar
                verificar_alternativa(hid, {"id": alt["id"], "accion": alt["accion"], "parametros": {}})
            except HTTPException as e:
                log.warning("No se pudo verificar %s de %s: %s", alt["id"], hid, e.detail)
    return repo.obtener_hallazgo(hid)


class Lamina(BaseModel):
    lamina: str = Field(min_length=1, max_length=200)


@app.get("/laminas", dependencies=[Depends(exigir_llave)])
def laminas():
    """Las láminas PDF disponibles para analizar (fase 9)."""
    return sorted(p.name for p in (RAIZ / "data" / "laminas").glob("*.pdf"))


@app.post("/laminas/analizar", dependencies=[Depends(exigir_llave)])
def analizar_lamina(body: Lamina):
    """Fase 9: la IA lee el cuadro de vanos de la lámina; el motor mide cada
    vano en el modelo y lo que no calza sale como hallazgo `vano_distinto`."""
    ruta = RAIZ / "data" / "laminas" / Path(body.lamina).name  # sin rutas fuera de la carpeta
    if not ruta.is_file():
        raise HTTPException(404, f"No existe la lámina {body.lamina}")
    exigir_ifc()
    from backend.agentes import lector_laminas
    from backend.motor import laminas as motor_laminas
    try:
        declarados = lector_laminas.leer(ruta)
    except ValueError as e:
        raise HTTPException(422, str(e))
    nuevos = motor_laminas.comparar(declarados, ruta.name)
    # Analizar dos veces la misma lámina no duplica hallazgos
    vistos = {(h["tipo"], tuple(h["elementos"]), h.get("evidencia", {}).get("dimension"))
              for h in repo.listar_hallazgos()}
    nuevos = [h for h in nuevos
              if (h["tipo"], tuple(h["elementos"]), h["evidencia"]["dimension"]) not in vistos]
    base = max((int(h["id"][2:]) for h in repo.listar_hallazgos()), default=0)
    for i, h in enumerate(nuevos, 1):
        h["id"] = f"H-{base + i:03d}"
    repo.insertar_hallazgos(nuevos)
    repo.registrar_evento("lamina_analizada", "agente", None,
                          {"lamina": ruta.name, "vanos_leidos": len(declarados),
                           "hallazgos_nuevos": [h["id"] for h in nuevos]})
    return {"lamina": ruta.name, "vanos_leidos": len(declarados), "hallazgos": nuevos}


@app.get("/hallazgos.bcf")
def exportar_bcf(limite: int = 100):
    """Los hallazgos activos como BCF 2.1, listos para cualquier visor BCF."""
    from backend.motor import bcf
    activos = [h for h in repo.listar_hallazgos() if h["estado"] != "descartado"]
    activos.sort(key=lambda h: int(h["id"][2:]))  # H-001… ya ordena por prioridad
    contenido = bcf.exportar(activos[:min(max(limite, 1), 500)])
    return Response(contenido, media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="hallazgos.bcf"'})


@app.get("/informe.pdf", dependencies=[Depends(exigir_llave)])  # trae la bitácora, misma llave que /eventos
def informe_pdf():
    """Informe ejecutivo: resumen, prioridades con su mejor alternativa y bitácora."""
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
