"""Lee el cuadro de vanos de una lámina PDF con el modelo de Anthropic.

La IA solo extrae lo que la lámina declara (código, piso y medidas); la
comparación contra el modelo la hace el motor (backend/motor/laminas.py).
Salida validada: si el JSON no calza se reintenta una vez, como el resto
de los agentes del repo.
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path

INSTRUCCION = (
    "Esta lámina de arquitectura trae un cuadro de vanos. Extrae cada fila y "
    "responde SOLO un arreglo JSON, sin texto alrededor, con objetos "
    '{"codigo": str, "piso": str, "ancho_mm": int, "alto_mm": int}. '
    "Copia el código tal cual aparece. Si una celda no se lee, omite la fila."
)


def _valida(filas: object) -> list[dict]:
    if not isinstance(filas, list) or not filas:
        raise ValueError("Se esperaba un arreglo JSON con filas")
    for f in filas:
        if not isinstance(f, dict) or not {"codigo", "ancho_mm", "alto_mm"} <= set(f):
            raise ValueError(f"Fila incompleta: {f!r}")
        int(f["ancho_mm"]); int(f["alto_mm"])
    return filas


def leer(ruta_pdf: Path) -> list[dict]:
    """Las filas del cuadro de vanos que declara la lámina."""
    import anthropic

    cliente = anthropic.Anthropic()
    documento = {
        "type": "document",
        "source": {"type": "base64", "media_type": "application/pdf",
                   "data": base64.standard_b64encode(ruta_pdf.read_bytes()).decode()},
    }
    pedido = INSTRUCCION
    for intento in (1, 2):
        r = cliente.messages.create(
            model=os.environ["ANTHROPIC_MODEL"],
            max_tokens=1500,
            messages=[{"role": "user", "content": [documento, {"type": "text", "text": pedido}]}],
        )
        texto = r.content[0].text.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
        try:
            return _valida(json.loads(texto))
        except (ValueError, json.JSONDecodeError) as e:
            if intento == 2:
                raise ValueError(f"La lámina no se pudo leer como cuadro de vanos: {e}")
            pedido = f"{INSTRUCCION}\nTu respuesta anterior no validó ({e}). Corrígela."
    raise AssertionError("inalcanzable")
