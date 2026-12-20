"""Compara el cuadro de vanos de una lámina contra el modelo de arquitectura.

La IA solo lee la lámina (backend/agentes/lector_laminas.py); aquí se mide:
cada vano declarado se busca por su código (el Tag de Revit) entre puertas y
ventanas, y si el ancho o el alto difieren más que la tolerancia, sale un
hallazgo `vano_distinto` con las dos medidas como evidencia.
"""
from __future__ import annotations

import ifcopenshell.util.element as ue
import ifcopenshell.util.placement as up
import ifcopenshell.util.unit as uu

from .cambios import abrir
from .ingesta import _nombre_piso, rutas_modelos

# ponytail: redondeos de Revit y de la lámina; bajo esto no es un error
TOLERANCIA_MM = 20

_CAMPOS = {"ancho_mm": "OverallWidth", "alto_mm": "OverallHeight"}


def comparar(declarados: list[dict], lamina: str) -> list[dict]:
    """Hallazgos `vano_distinto` (sin id: lo pone el servidor)."""
    modelo = abrir(rutas_modelos()["arquitectura"])
    a_metros = uu.calculate_unit_scale(modelo)
    por_codigo = {e.Tag: e for t in ("IfcDoor", "IfcWindow")
                  for e in modelo.by_type(t) if e.Tag}
    hallazgos = []
    for d in declarados:
        elemento = por_codigo.get(str(d.get("codigo", "")))
        if elemento is None:
            continue  # un código que no está en el modelo no se puede medir
        for campo, atributo in _CAMPOS.items():
            real = getattr(elemento, atributo, None)
            if real is None or d.get(campo) is None:
                continue
            real_mm = round(real * a_metros * 1000)
            if abs(int(d[campo]) - real_mm) <= TOLERANCIA_MM:
                continue
            contenedor = ue.get_container(elemento)
            posicion = (up.get_local_placement(elemento.ObjectPlacement)[:3, 3] * a_metros).tolist()
            hallazgos.append({
                "tipo": "vano_distinto",
                "severidad": "media",
                "elementos": [elemento.GlobalId],
                "especialidades": ["arquitectura"],
                "piso": _nombre_piso(contenedor.Name) if contenedor else d.get("piso", ""),
                "posicion": [round(v, 2) for v in posicion],
                "evidencia": {
                    "lamina": lamina,
                    "codigo_vano": str(d["codigo"]),
                    "dimension": campo.removesuffix("_mm"),
                    "lamina_mm": int(d[campo]),
                    "modelo_mm": real_mm,
                },
                "responsable": "arquitectura",
                "estado": "propuesto",
            })
    return hallazgos
