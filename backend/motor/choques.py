"""Choques y holguras entre especialidades con ifcopenshell.geom.tree.

Fase 1: solo los cruces geométricos sin ambigüedad (estructura × clima).
Los tipos que son reglas (cielo_bajo_altura, muro_sobre_pilar, vano_distinto)
llegan en fase 2.
"""
from __future__ import annotations

import multiprocessing

import ifcopenshell
import ifcopenshell.geom

from .ingesta import piso_de, tabla_pisos

DUCTOS = ["IfcDuctSegment", "IfcDuctFitting", "IfcAirTerminal"]
# ponytail: IfcPipeSegment/Fitting (26k elementos, sanitario) quedan fuera en fase 1;
# agregarlos si la demo necesita choques de cañerías.
TIPOS_POR_ESPECIALIDAD = {
    "arquitectura": ["IfcWall", "IfcSlab", "IfcCovering", "IfcColumn", "IfcBeam"],
    "estructura": ["IfcBeam", "IfcColumn", "IfcSlab", "IfcWall"],
    "clima": DUCTOS,
}
# (esp_a, clases_a, esp_b, clases_b, tipo, severidad, responsable, penetración mínima)
PAREJAS_CHOQUE = [
    ("estructura", ["IfcBeam"], "clima", DUCTOS, "viga_ducto", "alta", "clima", 0.01),
    ("estructura", ["IfcSlab"], "clima", DUCTOS, "losa_sin_pasada", "alta", "estructura", 0.01),
    # 5 cm: un tabique que solo roza o remata contra el pilar no es hallazgo
    ("arquitectura", ["IfcWall"], "estructura", ["IfcColumn"], "muro_sobre_pilar", "media", "arquitectura", 0.05),
]
HOLGURA_MIN_M = 0.10
TOLERANCIA_M = 0.01  # ignora roces menores a 1 cm
ORDEN_SEVERIDAD = {"alta": 0, "media": 1, "baja": 2}


def construir_arbol(modelos: dict[str, ifcopenshell.file]):
    """Un árbol con la geometría de los tipos relevantes de cada especialidad."""
    ajustes = ifcopenshell.geom.settings()
    # El backend por defecto (opencascade.brep) exige elementos nativos;
    # el de triángulos es el que usa ifcclash con el iterador normal.
    arbol = ifcopenshell.geom.tree(backend="opencascade.trianglebvh")
    conjuntos: dict[str, dict[str, list]] = {}
    for esp, modelo in modelos.items():
        por_clase = {c: modelo.by_type(c) for c in TIPOS_POR_ESPECIALIDAD[esp]}
        conjuntos[esp] = por_clase
        elementos = [e for elems in por_clase.values() for e in elems]
        if not elementos:
            continue
        it = ifcopenshell.geom.iterator(ajustes, modelo, multiprocessing.cpu_count(),
                                        include=elementos)
        if not it.initialize():
            continue
        while True:
            arbol.add_element(it.get())
            if not it.next():
                break
    return arbol, conjuntos


def _elems(conjuntos, esp, clases):
    return [e for c in clases for e in conjuntos[esp].get(c, [])]


def detectar(modelos: dict[str, ifcopenshell.file]) -> list[dict]:
    """Hallazgos del contrato (sin redactar), ordenados por severidad y magnitud."""
    pisos = tabla_pisos(modelos)
    arbol, conjuntos = construir_arbol(modelos)
    hallazgos: dict[tuple[str, str], dict] = {}

    def agregar(res, tipo, severidad, responsable, esp_a, esp_b, evidencia, gids_a):
        gid_a, gid_b = res.a.get_argument(0), res.b.get_argument(0)
        if gid_a not in gids_a:  # el árbol devuelve el par en orden arbitrario
            gid_a, gid_b = gid_b, gid_a
        clave = tuple(sorted((gid_a, gid_b)))
        previo = hallazgos.get(clave)
        if previo and previo["_magnitud"] >= abs(res.distance):
            return
        z = res.p1[2]
        hallazgos[clave] = {
            "tipo": tipo, "severidad": severidad,
            "elementos": [gid_a, gid_b],
            "especialidades": sorted({esp_a, esp_b}),
            "piso": piso_de(z, pisos),
            "posicion": [round(v, 2) for v in res.p1],
            "evidencia": evidencia(abs(res.distance)),
            "responsable": responsable, "estado": "propuesto",
            "_magnitud": abs(res.distance),
        }

    for esp_a, clases_a, esp_b, clases_b, tipo, sev, resp, minimo in PAREJAS_CHOQUE:
        a, b = _elems(conjuntos, esp_a, clases_a), _elems(conjuntos, esp_b, clases_b)
        if not a or not b:
            continue
        gids_a = {e.GlobalId for e in a}
        for res in arbol.clash_intersection_many(a, b, tolerance=minimo, check_all=True):
            if abs(res.distance) < minimo:
                continue
            agregar(res, tipo, sev, resp, esp_a, esp_b,
                    lambda d: {"penetracion_m": round(d, 3)}, gids_a)

    # Holgura de mantención: vigas demasiado cerca de ductos sin llegar a chocar.
    vigas = _elems(conjuntos, "estructura", ["IfcBeam"])
    ductos = _elems(conjuntos, "clima", DUCTOS)
    if vigas and ductos:
        gids_vigas = {e.GlobalId for e in vigas}
        for res in arbol.clash_clearance_many(vigas, ductos, clearance=HOLGURA_MIN_M):
            gid_a, gid_b = res.a.get_argument(0), res.b.get_argument(0)
            if tuple(sorted((gid_a, gid_b))) in hallazgos:
                continue  # ya es un choque
            agregar(res, "holgura_mantencion", "baja", "clima", "estructura", "clima",
                    lambda d: {"distancia_m": round(d, 3), "minimo_m": HOLGURA_MIN_M},
                    gids_vigas)

    return list(hallazgos.values())


def ordenar_y_numerar(hallazgos: list[dict]) -> list[dict]:
    """Orden por severidad y magnitud; asigna los ids H-001, H-002, ..."""
    orden = sorted(hallazgos,
                   key=lambda h: (ORDEN_SEVERIDAD[h["severidad"]], -h["_magnitud"]))
    for i, h in enumerate(orden, 1):
        h.pop("_magnitud")
        h["id"] = f"H-{i:03d}"
    return orden
