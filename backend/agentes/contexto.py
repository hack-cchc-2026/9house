"""Nombre de obra de un elemento: de un GlobalId a "viga del eje 3 entre D y E".

Los agentes nunca le pasan GlobalIds al modelo ni le piden que los escriba:
el modelo recibe estas descripciones y el servidor agrega las referencias.

Fuentes: data/vigas_por_eje.json (eje y tramo de cada viga) y el índice del
visor (clase y piso de todo elemento), el mismo que usa elementos.py.
"""
from __future__ import annotations

import json
from functools import lru_cache

from .elementos import RAIZ, _indice

NOMBRES = {"IfcBeam": "viga", "IfcColumn": "pilar", "IfcSlab": "losa", "IfcWall": "muro",
           "IfcCovering": "cielo", "IfcDuctSegment": "ducto de clima",
           "IfcDuctFitting": "pieza de ducto de clima", "IfcAirTerminal": "difusor de clima",
           "IfcWindow": "ventana", "IfcDoor": "puerta", "IfcOpeningElement": "vano"}


@lru_cache(maxsize=1)
def _vigas() -> dict[str, dict]:
    try:
        filas = json.loads((RAIZ / "data" / "vigas_por_eje.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {f["elemento"]: f for f in filas if "elemento" in f}


def describir(gid: str) -> str:
    """Cómo se le dice en obra. Sin datos del elemento: 'elemento'."""
    viga = _vigas().get(gid)
    if viga and viga.get("eje") and viga.get("tramo"):
        a, _, b = str(viga["tramo"]).partition("-")
        tramo = f" entre {a} y {b}" if b else f" tramo {a}"
        return f"viga del eje {viga['eje']}{tramo}"
    clase = _indice().get(gid, {}).get("clase")
    return NOMBRES.get(clase, "elemento")


def describir_todos(gids: list[str]) -> list[str]:
    return [describir(g) for g in gids]
