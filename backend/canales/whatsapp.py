"""Transporte de WhatsApp sobre la API de la nube de WhatsApp Business (Meta),
hablando la Graph API con `requests`, sin SDK.

Solo lo que cruza la red: validar el webhook, leer su carga, enviar un
mensaje y descargar un adjunto. Qué se dice y a quién lo decide servicio.py.

Sin WHATSAPP_TOKEN / WHATSAPP_PHONE_NUMBER_ID el canal queda en modo de
respaldo: nada sale a la red y los mensajes se ven en pantalla (GET /mensajes).
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import os
import re
from urllib.parse import quote, urlparse

import requests

log = logging.getLogger("compatibiliza.whatsapp")

GRAPH = "https://graph.facebook.com"
VERSION_POR_DEFECTO = "v23.0"
MAX_CUERPO = 4096         # límite de WhatsApp para un mensaje de texto
MAX_PIE = 1024            # límite del pie de una imagen
MAX_ADJUNTO = 16 * 2**20  # WhatsApp no entrega audios ni fotos de más de 16 MB
TIEMPO_S = 15
# Los adjuntos se bajan de una URL temporal que entrega la Graph API
_HOSTS_ADJUNTOS = ("fbsbx.com", "facebook.com", "whatsapp.net", "fbcdn.net")

ROLES = {
    "arquitectura": "Arquitecto",
    "estructura": "Calculista",
    "clima": "Clima",
    "coordinador": "Coordinador",
}
# Palabras con las que alguien dice su rol (el texto que deja escrito el QR).
_PALABRAS_ROL = (
    ("estructura", r"calculista|estructur"),
    ("arquitectura", r"arquitect"),
    ("clima", r"clima|hvac|ventilaci"),
    ("coordinador", r"coordinador|jefe de proyecto"),
)


def credenciales() -> tuple[str, str]:
    """(token de acceso, id del número de WhatsApp Business)."""
    return os.getenv("WHATSAPP_TOKEN", ""), os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")


def configurado() -> bool:
    return all(credenciales())


def _graph(ruta: str) -> str:
    return f"{GRAPH}/{os.getenv('WHATSAPP_API_VERSION') or VERSION_POR_DEFECTO}/{ruta}"


def normalizar(telefono: str) -> str:
    """'56 9 1234 5678' (como llega de Meta) → '+56912345678'."""
    return "+" + re.sub(r"\D", "", telefono)


def ocultar(telefono: str | None) -> str | None:
    """Para mostrar en pantalla: solo los últimos cuatro dígitos."""
    if not telefono:
        return None
    return telefono if telefono.startswith("simulado:") else f"…{telefono[-4:]}"


def rol_declarado(texto: str) -> str | None:
    """El rol que nombra el mensaje ('Soy calculista'), o None."""
    bajo = texto.lower()
    return next((rol for rol, patron in _PALABRAS_ROL if re.search(patron, bajo)), None)


# ---------------------------------------------------------------------- webhook

def firma_valida(cuerpo: bytes, firma: str, secreto: str) -> bool:
    """X-Hub-Signature-256: 'sha256=' + HMAC-SHA256 del cuerpo tal como llegó,
    con el secreto de la app de Meta."""
    esperada = "sha256=" + hmac.new(secreto.encode(), cuerpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperada, firma or "")


def desafio(modo: str, token: str, reto: str) -> str | None:
    """La verificación del webhook que hace Meta al configurarlo (GET): si el
    token es el nuestro se devuelve el reto; si no, None."""
    propio = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
    if modo == "subscribe" and propio and hmac.compare_digest(propio.encode(), token.encode()):
        return reto
    return None


def mensajes_del_webhook(carga: dict) -> list[dict]:
    """Los mensajes entrantes de una notificación de Meta, en el formato que
    entiende servicio.recibir: id, de, nombre, tipo, texto, adjunto y mime.
    Los avisos de estado (entregado, leído) no son mensajes y se ignoran."""
    _, propio = credenciales()
    salida: list[dict] = []
    for entrada in carga.get("entry") or []:
        for cambio in entrada.get("changes") or []:
            valor = cambio.get("value") or {}
            destino = (valor.get("metadata") or {}).get("phone_number_id")
            if propio and destino and destino != propio:
                continue  # otro número de la misma app
            nombres = {c.get("wa_id"): (c.get("profile") or {}).get("name")
                       for c in valor.get("contacts") or []}
            for m in valor.get("messages") or []:
                leido = _leer(m)
                if leido and m.get("from"):
                    salida.append({"id": m.get("id"), "de": m["from"],
                                   "nombre": nombres.get(m["from"]), **leido})
    return salida


def _leer(m: dict) -> dict | None:
    tipo = m.get("type")
    if tipo == "text":
        return {"tipo": "texto", "texto": (m.get("text") or {}).get("body", "")}
    if tipo == "audio":
        audio = m.get("audio") or {}
        return {"tipo": "audio", "texto": "", "adjunto": audio.get("id"),
                "mime": audio.get("mime_type", "")}
    if tipo == "image":
        imagen = m.get("image") or {}
        return {"tipo": "foto", "texto": imagen.get("caption", ""), "adjunto": imagen.get("id"),
                "mime": imagen.get("mime_type", "")}
    if tipo == "button":
        return {"tipo": "texto", "texto": (m.get("button") or {}).get("text", "")}
    if tipo == "interactive":
        interactivo = m.get("interactive") or {}
        elegido = interactivo.get("button_reply") or interactivo.get("list_reply") or {}
        return {"tipo": "texto", "texto": elegido.get("title", "")}
    if tipo == "reaction":
        # El pulgar arriba sobre un aviso vale como acuse; otra reacción no dice nada
        return {"tipo": "texto", "texto": "👍"} if (m.get("reaction") or {}).get("emoji") == "👍" else None
    return {"tipo": "otro", "texto": ""}  # sticker, video, documento, ubicación...


# ------------------------------------------------------------------------ envío

def enviar(telefono: str, texto: str, media_url: str | None = None) -> str:
    """Envía un mensaje y devuelve su id en WhatsApp. Con `media_url` sale como
    imagen con el texto de pie (o imagen y después texto, si no cabe).
    Lanza RuntimeError si falla."""
    if media_url and len(texto) <= MAX_PIE:
        return _publicar(telefono, {"type": "image", "image": {"link": media_url, "caption": texto}})
    if media_url:
        _publicar(telefono, {"type": "image", "image": {"link": media_url}})
    return _publicar(telefono, {"type": "text",
                                "text": {"body": texto[:MAX_CUERPO], "preview_url": False}})


def _publicar(telefono: str, mensaje: dict) -> str:
    token, numero_id = credenciales()
    cuerpo = {"messaging_product": "whatsapp", "recipient_type": "individual",
              "to": re.sub(r"\D", "", telefono), **mensaje}
    try:
        r = requests.post(_graph(f"{numero_id}/messages"), json=cuerpo,
                          headers={"Authorization": f"Bearer {token}"}, timeout=TIEMPO_S)
    except requests.RequestException as e:
        raise RuntimeError(f"WhatsApp no responde: {type(e).__name__}") from e
    if r.status_code >= 400:
        # Solo el código del error (131047: fuera de la ventana de 24 h; 131030: número
        # no autorizado en modo prueba). El mensaje de Meta puede traer el teléfono.
        try:
            codigo = (r.json().get("error") or {}).get("code")
        except ValueError:
            codigo = None
        raise RuntimeError(f"WhatsApp rechazó el mensaje (HTTP {r.status_code}, código {codigo})")
    return ((r.json().get("messages") or [{}])[0]).get("id", "")


def descargar_adjunto(media_id: str) -> tuple[bytes, str]:
    """(contenido, tipo MIME) de un adjunto entrante. Meta entrega un id; con
    él se pide una URL temporal y de ahí se baja, las dos veces con el token.
    El token solo se le presenta a hosts de Meta."""
    if not re.fullmatch(r"[\w.-]{1,128}", media_id or ""):
        raise ValueError("Id de adjunto inválido")
    token, _ = credenciales()
    cabecera = {"Authorization": f"Bearer {token}"}
    ficha = requests.get(_graph(media_id), headers=cabecera, timeout=TIEMPO_S)
    ficha.raise_for_status()
    datos = ficha.json()
    url = datos.get("url") or ""
    host = urlparse(url).hostname or ""
    if urlparse(url).scheme != "https" or not any(
            host == h or host.endswith("." + h) for h in _HOSTS_ADJUNTOS):
        raise ValueError("Adjunto fuera de Meta")
    with requests.get(url, headers=cabecera, timeout=TIEMPO_S, stream=True) as r:
        r.raise_for_status()
        contenido = r.raw.read(MAX_ADJUNTO + 1, decode_content=True)
        if len(contenido) > MAX_ADJUNTO:
            raise ValueError("Adjunto demasiado grande")
        return contenido, datos.get("mime_type") or r.headers.get("Content-Type", "application/octet-stream")


def enlaces_por_rol() -> dict:
    """Lo que la web necesita para dibujar los QR: un enlace wa.me por rol que
    abre el chat con el número del proyecto y el rol ya escrito. Ese primer
    mensaje registra el teléfono y abre la ventana de 24 h para responderle."""
    numero = re.sub(r"\D", "", os.getenv("WHATSAPP_NUMERO", ""))

    def wa(texto: str) -> str | None:
        return f"https://wa.me/{numero}?text={quote(texto)}" if numero else None

    return {
        "modo": "meta" if configurado() else "respaldo",
        "numero": f"+{numero}" if numero else None,
        "roles": [{"rol": rol, "nombre": nombre, "texto": f"Soy {nombre.lower()}",
                   "enlace": wa(f"Soy {nombre.lower()}")}
                  for rol, nombre in ROLES.items() if rol != "coordinador"],
    }
