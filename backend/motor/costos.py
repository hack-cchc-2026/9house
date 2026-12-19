"""Costo en CLP de una alternativa: cantidad medida del modelo × precio unitario.

Los precios salen de data/precios_ejemplo.csv (datos de ejemplo, declarados
así en la demo). La cantidad se mide de la geometría: metros lineales del
ducto (su dimensión mayor), m² del cielo (su planta), o unidad fija.
"""
from __future__ import annotations

import csv

from .cambios import _caja_elemento, abrir, localizar
from .ingesta import RAIZ, rutas_modelos

# acción del catálogo → (código de partida, unidad)
PARTIDAS = {
    "subir_ducto": ("DUC-REL", "ml"),
    "desviar_ducto": ("DUC-DES", "ml"),
    "bajar_cielo": ("CIE-BAJ", "m2"),
    "pasada_con_refuerzo": ("PAS-REF", "un"),
}

_PRECIOS: dict[str, dict] | None = None


def precios() -> dict[str, dict]:
    """{codigo: fila} de precios_ejemplo.csv, con precio_clp como número."""
    global _PRECIOS
    if _PRECIOS is None:
        with open(RAIZ / "data" / "precios_ejemplo.csv", encoding="utf-8") as f:
            _PRECIOS = {fila["codigo"]: {**fila, "precio_clp": float(fila["precio_clp"])}
                        for fila in csv.DictReader(f)}
    return _PRECIOS


def costo_alternativa(accion: str, gid: str | None = None, carpeta=None) -> dict:
    """Costo de la acción sobre el elemento gid (no hace falta para unidad fija)."""
    if accion not in PARTIDAS:
        raise ValueError(f"Acción {accion!r} sin partida de costo")
    codigo, unidad = PARTIDAS[accion]
    fila = precios()[codigo]

    if unidad == "un" or gid is None:
        cantidad = 1.0
    else:
        _, modelo, elemento = localizar(gid, rutas_modelos(carpeta))
        lo, hi = _caja_elemento(modelo, elemento)
        dims = sorted(float(h - l) for l, h in zip(lo, hi))
        # ml: la dimensión mayor ≈ largo del tramo; m2: las dos mayores ≈ planta.
        # Partida mínima de 1 unidad: mover medio metro igual cuesta la cuadrilla.
        cantidad = max(1.0, round(dims[2] if unidad == "ml" else dims[2] * dims[1], 2))

    return {"codigo": codigo, "partida": fila["partida"], "unidad": unidad,
            "cantidad": cantidad, "precio_unitario_clp": fila["precio_clp"],
            "costo_clp": round(cantidad * fila["precio_clp"]), "nota": fila["nota"]}
