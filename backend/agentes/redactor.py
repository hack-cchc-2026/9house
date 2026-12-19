"""Agente redactor (fase 3): escribe la observación y la consulta de un hallazgo.

Entra un hallazgo del contrato; sale {"observacion", "consulta",
"requiere_revision"} y el origen del texto ("agente" o "plantilla").

Quién hace qué (regla de oro):
- El motor ya calculó tipo, piso, responsable y evidencia: el modelo no los
  cambia, solo los pone en palabras de obra.
- El modelo escribe dos textos. El número de la RDI y las referencias al
  modelo (GlobalId) los pone el servidor.
- Si no hay llave, o la salida falla dos veces, redacta una plantilla
  determinista con los mismos datos. En el segundo caso el hallazgo queda
  marcado "requiere revisión".
"""
from __future__ import annotations

import json
import re

from . import base, contexto

MAX_OBSERVACION = 400
MAX_SOLICITUD = 600
ESPECIALIDAD = {"arquitectura": "Arquitectura", "estructura": "Estructura (calculista)",
                "clima": "Clima", "coordinador": "Coordinación"}

ESQUEMA = {
    "type": "object",
    "properties": {
        "observacion": {"type": "string",
                        "description": "Qué pasa y dónde, en una o dos frases, con las medidas."},
        "solicitud": {"type": "string",
                      "description": "Qué se le pide al responsable, sin número de RDI."},
    },
    "required": ["observacion", "solicitud"],
    "additionalProperties": False,
}

SISTEMA = """Eres el redactor de Compatibiliza, el coordinador de un proyecto de edificación. \
Redactas en español de Chile, técnico y de obra: directo, sin adornos ni saludos.

Recibes un hallazgo detectado por el motor geométrico (un conflicto entre especialidades) \
con sus medidas. Escribes dos textos:

- observacion: qué pasa y dónde, en una o dos frases. Nombra los elementos como vienen en \
"elementos" y el piso, y da las medidas de "evidencia" en centímetros (en metros si pasan de 1 m).
- solicitud: lo que se le pide a la especialidad responsable, en una o dos frases. Es una \
consulta (RDI): pide una definición o una corrección, no la impone. Dirígela a la especialidad \
de "responsable".

Reglas:
- Usa solo los datos del hallazgo. No inventes medidas, ejes, recintos ni causas.
- No escribas el número de la RDI, códigos de hallazgo ni identificadores del modelo: los \
agrega el sistema.
- Lo que toca estructura lo define el calculista: nunca propongas perforar, cortar o \
modificar una viga, losa o pilar como algo decidido.
- Texto plano, sin Markdown ni listas. Va a un teléfono."""

_GID = re.compile(r"\b[0-9A-Za-z_$]{22}\b")


def _medida(m: float) -> str:
    """0.08 → '8 cm'; 1.86 → '1,86 m'."""
    if abs(m) < 1:
        cm = round(m * 100, 1)
        return f"{cm:g} cm".replace(".", ",")
    return f"{m:.2f} m".replace(".", ",")


_FEMENINOS = {"viga", "losa", "pieza", "ventana", "puerta"}


def _con_articulo(nombre: str) -> str:
    return ("la " if nombre.split()[0] in _FEMENINOS else "el ") + nombre


def _plantilla(h: dict, nombres: list[str]) -> tuple[str, str]:
    """(observacion, solicitud) sin modelo: mismas cifras, frase fija por tipo.
    No depende del orden de los elementos en el hallazgo."""
    ev, piso = h.get("evidencia") or {}, h.get("piso", "s/p")
    par = " y ".join(_con_articulo(n) for n in nombres[:2]) or "dos elementos"
    quien = ESPECIALIDAD.get(h.get("responsable"), "la especialidad responsable")
    pen = _medida(float(ev.get("penetracion_m", 0)))
    tipo = h["tipo"]
    if tipo == "viga_ducto":
        return (f"En el piso {piso} se cruzan {par} en {pen}.",
                f"Se solicita a {quien} reubicar o desviar el ducto para despejar la viga, "
                "o indicar la solución que propone.")
    if tipo == "losa_sin_pasada":
        return (f"En el piso {piso} se cruzan {par} en {pen} y el modelo de estructura "
                "no tiene pasada en ese punto.",
                f"Se solicita a {quien} confirmar si se puede ejecutar una pasada en la losa "
                "en esa posición, o indicar la alternativa.")
    if tipo == "holgura_mantencion":
        return (f"En el piso {piso}, entre {par} quedan "
                f"{_medida(float(ev.get('distancia_m', 0)))} libres; el mínimo para mantención "
                f"es {_medida(float(ev.get('minimo_m', 0)))}.",
                f"Se solicita a {quien} revisar el trazado para dejar la holgura mínima.")
    if tipo == "muro_sobre_pilar":
        return (f"En el piso {piso} se superponen {par} en {pen}.",
                f"Se solicita a {quien} ajustar el trazado del muro para que remate contra el pilar.")
    if tipo == "vano_distinto":
        return (f"En el piso {piso}, el vano mide {_medida(float(ev.get('ancho_arquitectura_m', 0)))} "
                f"en arquitectura y {_medida(float(ev.get('ancho_estructura_m', 0)))} en estructura; "
                f"el proyecto usa {_medida(float(ev.get('convencion_proyecto_m', 0)))} de diferencia.",
                f"Se solicita a {quien} confirmar el ancho definitivo del vano para alinear "
                "ambos modelos.")
    if tipo == "cielo_bajo_altura":
        return (f"En el piso {piso}, el cielo deja {_medida(float(ev.get('altura_libre_m', 0)))} "
                f"de altura libre; el mínimo es {_medida(float(ev.get('minimo_m', 0)))}.",
                f"Se solicita a {quien} subir el cielo o justificar la altura.")
    return (f"En el piso {piso} hay un conflicto entre {par}.",
            f"Se solicita a {quien} revisar el conflicto.")


def _validar(datos: dict) -> list[str]:
    problemas = []
    for campo, tope in (("observacion", MAX_OBSERVACION), ("solicitud", MAX_SOLICITUD)):
        texto = datos[campo].strip()
        if not texto:
            problemas.append(f"{campo} está vacío")
        elif len(texto) > tope:
            problemas.append(f"{campo} pasa de {tope} caracteres")
        if _GID.search(texto):
            problemas.append(f"{campo} trae un identificador del modelo")
        if re.search(r"\bRDI\b|\bH-\d{3,}", texto):
            problemas.append(f"{campo} trae un número de RDI o de hallazgo")
    return problemas


def numero_rdi(hid: str) -> str:
    """H-012 → RDI-012. Un hallazgo, una RDI: sin contador ni choques."""
    return f"RDI-{int(hid.split('-')[1]):03d}"


def redactar(hallazgo: dict, cliente=None) -> tuple[dict, str]:
    """({"observacion", "consulta", "requiere_revision"}, origen)."""
    nombres = contexto.describir_todos(hallazgo.get("elementos", []))
    # Al modelo solo le llegan campos del motor: nada escrito por terceros
    # (motivos, respuestas de WhatsApp) entra al prompt.
    pedido = {"tipo": hallazgo["tipo"], "severidad": hallazgo["severidad"],
              "piso": hallazgo.get("piso"), "elementos": nombres,
              "especialidades": hallazgo.get("especialidades"),
              "responsable": hallazgo.get("responsable"),
              "evidencia": hallazgo.get("evidencia")}
    habia_agente = cliente is not None or base.disponible()
    datos = base.pedir_json(SISTEMA, "Hallazgo:\n" + json.dumps(pedido, ensure_ascii=False),
                            ESQUEMA, _validar, cliente)
    if datos:
        observacion, solicitud, origen = datos["observacion"].strip(), datos["solicitud"].strip(), "agente"
    else:
        (observacion, solicitud), origen = _plantilla(hallazgo, nombres), "plantilla"

    refs = ", ".join(hallazgo.get("elementos", [])[:4])
    # El código del hallazgo va en el texto: con él responde el especialista por WhatsApp.
    consulta = (f"{numero_rdi(hallazgo['id'])} ({hallazgo['id']}): {solicitud}"
                + (f" Ref. modelo: {refs}." if refs else ""))
    return ({"observacion": observacion, "consulta": consulta,
             # Había agente y no sirvió: una persona debe mirar el texto.
             "requiere_revision": habia_agente and origen == "plantilla"}, origen)
