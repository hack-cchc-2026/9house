"""Búsqueda de elementos para el agente: de "la viga del tercer piso" a un GlobalId.

Fuentes, de la más a la menos precisa:
- data/alias_elementos.json (opcional): {"eje C piso 3": "<GlobalId>"}. Los
  IFC de BIM4LCA no traen ejes, así que los nombres de obra se cargan aquí.
- El índice del visor (GlobalId → especialidad, clase, piso), el mismo que
  usa la web para resaltar.
- Los hallazgos: qué elementos ya están en conflicto. Ordenan los candidatos
  (de lo que se habla en obra es de lo que tiene problemas).
"""
from __future__ import annotations

import json
import os
import unicodedata
from functools import lru_cache
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
MAX_CANDIDATOS = 8
CLASES = {"viga": ("IfcBeam",), "pilar": ("IfcColumn",), "losa": ("IfcSlab",),
          "muro": ("IfcWall",), "cielo": ("IfcCovering",),
          "ducto": ("IfcDuctSegment", "IfcDuctFitting")}


def _json(ruta: Path) -> dict:
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


@lru_cache(maxsize=1)
def _indice() -> dict[str, dict]:
    ruta = os.getenv("INDICE_ELEMENTOS") or RAIZ / "web" / "public" / "modelos" / "indice.json"
    return _json(Path(ruta))


@lru_cache(maxsize=1)
def _alias() -> dict[str, str]:
    return {_plano(k): v for k, v in _json(RAIZ / "data" / "alias_elementos.json").items()}


def _plano(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFD", texto.lower())
    return " ".join("".join(c for c in sin_tildes if unicodedata.category(c) != "Mn").split())


def buscar(hallazgos: list[dict], clase: str | None = None, piso: str | None = None,
           especialidad: str | None = None, hallazgo_id: str | None = None,
           alias: str | None = None) -> dict:
    """{"total": n, "candidatos": [...]} con a lo más MAX_CANDIDATOS, primero
    los que participan en más hallazgos."""
    indice = _indice()
    por_elemento: dict[str, list[dict]] = {}
    for h in hallazgos:
        if h.get("estado") == "descartado":
            continue
        for gid in h["elementos"]:
            por_elemento.setdefault(gid, []).append(h)

    def ficha(gid: str, **extra) -> dict:
        datos = indice.get(gid, {})
        hs = por_elemento.get(gid, [])
        return {"gid": gid, "clase": datos.get("clase"), "especialidad": datos.get("especialidad"),
                "piso": datos.get("piso") or (hs[0]["piso"] if hs else None),
                "n_hallazgos": len(hs), "hallazgos": [h["id"] for h in hs[:3]], **extra}

    if alias:
        clave = _plano(alias)
        calzan = [ficha(gid, alias=nombre) for nombre, gid in _alias().items()
                  if clave in nombre or nombre in clave]
        if calzan:
            return {"total": len(calzan), "candidatos": calzan[:MAX_CANDIDATOS]}

    if hallazgo_id:
        h = next((h for h in hallazgos if h["id"] == hallazgo_id.upper()), None)
        if h is None:
            return {"total": 0, "candidatos": [], "nota": f"No existe el hallazgo {hallazgo_id}"}
        universo = list(h["elementos"])
    else:
        # Sin índice del visor solo se conocen los elementos con hallazgos
        universo = list(indice) if indice else list(por_elemento)

    clases = CLASES.get(clase or "", ())
    piso_n = (piso or "").upper().replace("A", "a") if piso else None
    fichas = [ficha(gid) for gid in universo]
    calzan = [f for f in fichas
              if (not clases or f["clase"] in clases)
              and (not piso_n or f["piso"] == piso_n)
              and (not especialidad or f["especialidad"] == especialidad)]
    calzan.sort(key=lambda f: -f["n_hallazgos"])
    resultado = {"total": len(calzan), "candidatos": calzan[:MAX_CANDIDATOS]}
    if alias:
        resultado["nota"] = f"El proyecto no tiene cargado el alias '{alias}'"
    if clases and not indice:
        resultado["nota"] = "Sin índice del modelo: no se puede filtrar por clase"
    return resultado
