"""Audio de WhatsApp → texto.

Habla el formato de /audio/transcriptions que comparten OpenAI y Groq, así
el proveedor se cambia por variables de entorno sin tocar código:

    TRANSCRIPCION_API_KEY   la llave (sin ella no hay transcripción)
    TRANSCRIPCION_URL       por defecto, la de OpenAI
    TRANSCRIPCION_MODELO    por defecto, whisper-1
"""
from __future__ import annotations

import logging
import os

import requests

log = logging.getLogger("compatibiliza.transcripcion")

URL_POR_DEFECTO = "https://api.openai.com/v1/audio/transcriptions"
EXTENSIONES = {"audio/ogg": "ogg", "audio/mpeg": "mp3", "audio/mp4": "m4a",
               "audio/amr": "amr", "audio/wav": "wav", "audio/webm": "webm"}
# Vocabulario de obra: ayuda al modelo con palabras que confunde.
PISTA = "Obra de construcción en Chile: viga, losa, pilar, ducto, cielo, eje, pasada, calculista."


def disponible() -> bool:
    return bool(os.getenv("TRANSCRIPCION_API_KEY"))


def transcribir(audio: bytes, mime: str) -> str | None:
    """El texto del audio, o None si no hay llave o el servicio falla
    (el audio igual queda en la bitácora; nada se pierde)."""
    llave = os.getenv("TRANSCRIPCION_API_KEY")
    if not llave:
        return None
    tipo = mime.split(";")[0].strip()  # WhatsApp manda 'audio/ogg; codecs=opus'
    nombre = f"audio.{EXTENSIONES.get(tipo, 'ogg')}"
    try:
        r = requests.post(
            os.getenv("TRANSCRIPCION_URL") or URL_POR_DEFECTO,
            headers={"Authorization": f"Bearer {llave}"},
            files={"file": (nombre, audio, tipo)},
            data={"model": os.getenv("TRANSCRIPCION_MODELO") or "whisper-1",
                  "language": "es", "prompt": PISTA},
            timeout=60)
        r.raise_for_status()
        return (r.json().get("text") or "").strip() or None
    except (requests.RequestException, ValueError) as e:
        log.warning("Transcripción falló: %s", type(e).__name__)
        return None
