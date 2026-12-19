"""Base común de los agentes que devuelven JSON (redactor y alternativas).

Una sola función, `pedir_json`: llama a la API de Claude con salida
estructurada (`output_config.format`), valida contra el esquema y contra las
reglas del agente, reintenta una vez contándole al modelo qué falló y, si no
sirve, devuelve None. Quien llama decide el respaldo (plantilla determinista
y marca "requiere revisión"): un agente caído nunca bota la API.

El cliente se inyecta en las pruebas, igual que en interprete.py.
"""
from __future__ import annotations

import json
import logging
import os
from typing import Callable

from jsonschema import Draft202012Validator

log = logging.getLogger("compatibiliza.agente")

MODELO_POR_DEFECTO = "claude-opus-5-5"
TIEMPO_MAX_S = 45.0  # por llamada; el SDK ya reintenta errores de red y 429
INTENTOS = 2         # el original y un reintento (CLAUDE.md §8)


def disponible() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"))


def _texto(respuesta) -> str:
    return "\n".join(b.text for b in respuesta.content if b.type == "text").strip()


def pedir_json(sistema: str, usuario: str, esquema: dict,
               validar: Callable[[dict], list[str]] | None = None,
               cliente=None) -> dict | None:
    """El objeto que cumple `esquema` y `validar`, o None si no hay agente o
    falló dos veces. `validar` devuelve la lista de problemas (vacía = sirve)."""
    if cliente is None:
        if not disponible():
            return None
        import anthropic
        cliente = anthropic.Anthropic()

    validador = Draft202012Validator(esquema)
    pedido = usuario
    for intento in range(1, INTENTOS + 1):
        try:
            respuesta = cliente.messages.create(
                model=os.getenv("ANTHROPIC_MODEL") or MODELO_POR_DEFECTO,
                max_tokens=4000,
                system=sistema,
                messages=[{"role": "user", "content": pedido}],
                # Tarea acotada: poco razonamiento. El formato lo garantiza la API;
                # en este modelo no se puede forzar una herramienta (tool_choice).
                output_config={"effort": "low",
                               "format": {"type": "json_schema", "schema": esquema}},
                timeout=TIEMPO_MAX_S,
            )
        except Exception as e:  # red, cuota, llave: el respaldo se hace cargo
            log.warning("El agente no respondió (%s)", type(e).__name__)
            return None

        problemas: list[str]
        datos = None
        if respuesta.stop_reason != "end_turn":  # refusal, max_tokens...
            problemas = [f"la respuesta terminó por {respuesta.stop_reason}"]
        else:
            try:
                datos = json.loads(_texto(respuesta))
                problemas = [e.message for e in validador.iter_errors(datos)]
            except ValueError:
                problemas = ["la respuesta no es JSON"]
        if not problemas and validar is not None:
            problemas = validar(datos)
        if not problemas:
            return datos

        log.warning("Salida del agente rechazada (intento %d): %s", intento, problemas[0])
        # Reintento como pedido nuevo: no se reenvía la respuesta fallida.
        pedido = (f"{usuario}\n\nUn intento anterior se rechazó por: "
                  f"{'; '.join(problemas[:3])}. Corrígelo.")
    return None
