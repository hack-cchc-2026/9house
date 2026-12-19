"""Transporte de WhatsApp sobre la API REST de Twilio, sin SDK.

Solo lo que cruza la red: validar la firma del webhook, enviar un mensaje y
descargar un adjunto. Qué se dice y a quién lo decide servicio.py.

Sin TWILIO_ACCOUNT_SID / TWILIO_AUTH_TOKEN / TWILIO_WHATSAPP_FROM el canal
queda en modo de respaldo: nada sale a la red y los mensajes se ven en
pantalla (GET /mensajes).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import os
import re
from urllib.parse import quote, urlparse

import requests

log = logging.getLogger("compatibiliza.whatsapp")

API_TWILIO = "https://api.twilio.com/2010-04-01"
MAX_CUERPO = 1600        # límite de Twilio para el cuerpo de un mensaje
MAX_ADJUNTO = 16 * 2**20  # WhatsApp no entrega adjuntos de más de 16 MB
TIEMPO_S = 15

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


def credenciales() -> tuple[str, str, str]:
    return (os.getenv("TWILIO_ACCOUNT_SID", ""), os.getenv("TWILIO_AUTH_TOKEN", ""),
            os.getenv("TWILIO_WHATSAPP_FROM", ""))


def configurado() -> bool:
    return all(credenciales())


def normalizar(telefono: str) -> str:
    """'whatsapp:+56 9 1234 5678' → '+56912345678'."""
    return "+" + re.sub(r"\D", "", telefono.removeprefix("whatsapp:"))


def ocultar(telefono: str | None) -> str | None:
    """Para mostrar en pantalla: solo los últimos cuatro dígitos."""
    if not telefono:
        return None
    return telefono if telefono.startswith("simulado:") else f"…{telefono[-4:]}"


def rol_declarado(texto: str) -> str | None:
    """El rol que nombra el mensaje ('Soy calculista'), o None."""
    bajo = texto.lower()
    return next((rol for rol, patron in _PALABRAS_ROL if re.search(patron, bajo)), None)


def firma_valida(url: str, parametros: dict[str, str], firma: str, token: str) -> bool:
    """X-Twilio-Signature: HMAC-SHA1 de la URL pública seguida de cada
    parámetro del formulario (clave y valor, ordenados por clave)."""
    base = url + "".join(k + parametros[k] for k in sorted(parametros))
    esperada = base64.b64encode(
        hmac.new(token.encode(), base.encode("utf-8"), hashlib.sha1).digest()).decode()
    return hmac.compare_digest(esperada, firma or "")


def enviar(telefono: str, texto: str, media_url: str | None = None) -> str:
    """Envía por Twilio y devuelve el MessageSid. Lanza RuntimeError si falla."""
    sid, token, desde = credenciales()
    datos = {"From": f"whatsapp:{normalizar(desde)}", "To": f"whatsapp:{telefono}",
             "Body": texto[:MAX_CUERPO]}
    if media_url:
        datos["MediaUrl"] = media_url
    try:
        r = requests.post(f"{API_TWILIO}/Accounts/{sid}/Messages.json",
                          data=datos, auth=(sid, token), timeout=TIEMPO_S)
    except requests.RequestException as e:
        raise RuntimeError(f"Twilio no responde: {type(e).__name__}") from e
    if r.status_code >= 400:
        # El cuerpo del error de Twilio no trae secretos, pero sí el teléfono: no se registra.
        raise RuntimeError(f"Twilio rechazó el mensaje (HTTP {r.status_code})")
    return r.json().get("sid", "")


def descargar_adjunto(url: str) -> tuple[bytes, str]:
    """(contenido, tipo MIME) de un adjunto entrante. Solo hosts de Twilio:
    la URL viene en el webhook y con las credenciales puestas no se le
    entrega a cualquier servidor."""
    host = urlparse(url).hostname or ""
    if urlparse(url).scheme != "https" or not (host == "twilio.com" or host.endswith(".twilio.com")):
        raise ValueError("Adjunto fuera de Twilio")
    sid, token, _ = credenciales()
    with requests.get(url, auth=(sid, token), timeout=TIEMPO_S, stream=True) as r:
        r.raise_for_status()
        contenido = r.raw.read(MAX_ADJUNTO + 1, decode_content=True)
        if len(contenido) > MAX_ADJUNTO:
            raise ValueError("Adjunto demasiado grande")
        return contenido, r.headers.get("Content-Type", "application/octet-stream")


def enlaces_por_rol() -> dict:
    """Lo que la web necesita para dibujar los QR. En el sandbox de Twilio
    cada teléfono se une una vez con 'join <código>' y después dice su rol."""
    numero = re.sub(r"\D", "", os.getenv("TWILIO_WHATSAPP_FROM", ""))
    codigo = os.getenv("TWILIO_SANDBOX_CODE", "").strip()

    def wa(texto: str) -> str | None:
        return f"https://wa.me/{numero}?text={quote(texto)}" if numero else None

    return {
        "modo": "twilio" if configurado() else "respaldo",
        "numero": f"+{numero}" if numero else None,
        "unirse": wa(f"join {codigo}") if codigo else None,
        "roles": [{"rol": rol, "nombre": nombre, "texto": f"Soy {nombre.lower()}",
                   "enlace": wa(f"Soy {nombre.lower()}")}
                  for rol, nombre in ROLES.items() if rol != "coordinador"],
    }
