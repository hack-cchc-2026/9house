"""Agente de alternativas (fase 6): propone soluciones del catálogo cerrado.

Reparto del trabajo (regla de oro):
- El CÓDIGO decide qué acciones del catálogo aplican a cada tipo de hallazgo
  y quién las aprueba. El modelo no puede salirse: el esquema de salida solo
  acepta esas acciones.
- El MODELO ordena las aplicables de la más a la menos conveniente y
  justifica cada una en una frase para el coordinador.
- El MOTOR calcula el desplazamiento, verifica en una copia y pone el costo
  (POST /hallazgos/{id}/verificar). Aquí no se toca geometría.
- pasada_con_refuerzo nunca se verifica ni se aplica: se propone marcada
  "requiere calculista".
"""
from __future__ import annotations

import json

from . import base, contexto

# acción → (quién aprueba, la verifica el motor)
CATALOGO = {
    "subir_ducto": ("coordinador", True),
    "desviar_ducto": ("coordinador", True),
    "bajar_cielo": ("coordinador", True),
    "pasada_con_refuerzo": ("calculista", False),
}

# tipo de hallazgo → acciones aplicables, en el orden por defecto.
# Solo donde el hallazgo trae el elemento que la acción mueve (un ducto de
# clima) o un elemento estructural que admite pasada. bajar_cielo queda en
# el catálogo para hallazgos con un cielo que estorba; ninguno de los seis
# tipos actuales lo pide (en cielo_bajo_altura bajar el cielo lo empeora).
APLICABLES = {
    "viga_ducto": ["desviar_ducto", "subir_ducto", "pasada_con_refuerzo"],
    "losa_sin_pasada": ["desviar_ducto", "pasada_con_refuerzo"],
    "holgura_mantencion": ["desviar_ducto"],
    "cielo_bajo_altura": [],
    "muro_sobre_pilar": [],
    "vano_distinto": [],
}

POR_DEFECTO = {
    "subir_ducto": "Sube el ducto sobre el elemento estructural; el motor calcula cuánto.",
    "desviar_ducto": "Pasa el ducto bajo el elemento estructural; el motor calcula cuánto.",
    "bajar_cielo": "Baja el cielo para dar espacio al trazado.",
    "pasada_con_refuerzo": "Atraviesa el elemento con una pasada reforzada; la define el calculista.",
}

MAX_JUSTIFICACION = 240

SISTEMA = """Eres Compatibiliza, el coordinador de un proyecto de edificación. Para un \
conflicto entre especialidades recibes las únicas soluciones posibles ("acciones") y debes \
ordenarlas de la más a la menos conveniente, con una frase de justificación cada una, en \
español de Chile y lenguaje de obra.

Criterio: primero lo que no toca estructura y cuesta menos en obra. Una pasada en un \
elemento estructural va al final y siempre depende del calculista.

Reglas:
- Devuelve todas las acciones recibidas, una vez cada una, y ninguna otra.
- No inventes medidas, desplazamientos ni costos: los calcula el motor después.
- Texto plano, sin Markdown."""


def aplicables(tipo: str) -> list[str]:
    return list(APLICABLES.get(tipo, []))


def _esquema(acciones: list[str]) -> dict:
    return {
        "type": "object",
        "properties": {"alternativas": {
            "type": "array",
            "items": {"type": "object",
                      "properties": {"accion": {"enum": acciones},
                                     "justificacion": {"type": "string"}},
                      "required": ["accion", "justificacion"],
                      "additionalProperties": False}}},
        "required": ["alternativas"],
        "additionalProperties": False,
    }


def proponer(hallazgo: dict, cliente=None) -> tuple[list[dict], str]:
    """(alternativas del contrato sin verificar, origen). Lista vacía si el
    catálogo no tiene nada para ese tipo: lo resuelve el especialista."""
    acciones = aplicables(hallazgo["tipo"])
    if not acciones:
        return [], "catalogo"

    def validar(datos: dict) -> list[str]:
        dadas = [a["accion"] for a in datos["alternativas"]]
        problemas = []
        if sorted(dadas) != sorted(acciones):
            problemas.append(f"deben venir exactamente estas acciones, una vez cada una: {acciones}")
        if any(not a["justificacion"].strip() or len(a["justificacion"]) > MAX_JUSTIFICACION
               for a in datos["alternativas"]):
            problemas.append(f"cada justificación debe tener texto y hasta {MAX_JUSTIFICACION} caracteres")
        return problemas

    orden, origen = [(a, POR_DEFECTO[a]) for a in acciones], "catalogo"
    if len(acciones) > 1 or cliente is not None:  # con una sola no hay nada que ordenar
        pedido = {"tipo": hallazgo["tipo"], "piso": hallazgo.get("piso"),
                  "elementos": contexto.describir_todos(hallazgo.get("elementos", [])),
                  "evidencia": hallazgo.get("evidencia"),
                  "acciones": {a: POR_DEFECTO[a] for a in acciones}}
        datos = base.pedir_json(SISTEMA, "Conflicto:\n" + json.dumps(pedido, ensure_ascii=False),
                                _esquema(acciones), validar, cliente)
        if datos:
            orden = [(a["accion"], a["justificacion"].strip()) for a in datos["alternativas"]]
            origen = "agente"

    # Id, quién aprueba y campos de verificación los pone el servidor.
    return ([{"id": f"A{i}", "accion": accion, "parametros": {},
              "requiere": CATALOGO[accion][0], "justificacion": texto,
              "choques_nuevos": None, "costo_clp": None}
             for i, (accion, texto) in enumerate(orden, 1)], origen)
