"""Ubica cada viga de estructura por eje, tramo y piso: data/vigas_por_eje.json
y data/alias_elementos.json (nombres de obra → GlobalId para el agente).

El IFC de estructura no trae ejes; arquitectura sí (IfcGrid, letras y números).
Con este índice el agente intérprete resuelve "la viga del eje C del piso 3"
a un GlobalId sin adivinar. Uso: python scripts/indexar_ejes.py
"""
from __future__ import annotations

import json
import multiprocessing
import sys
from pathlib import Path

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.placement
import ifcopenshell.util.unit
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from backend.motor import ingesta  # noqa: E402

PARALELO_MAX_GRADOS = 5.0
DISTANCIA_EJE_MAX_M = 0.6
SALIDA = RAIZ / "data" / "vigas_por_eje.json"
ALIAS = RAIZ / "data" / "alias_elementos.json"  # lo lee backend/agentes/elementos.py
NOMBRE_PISO = {"SS": "subsuelo"}


def alias_de(indice: list[dict]) -> dict[str, str]:
    """{"viga eje 3 entre D y E piso 3": GlobalId, ...}: nombres de obra para el agente."""
    alias: dict[str, str] = {}
    for viga in indice:
        extremos = viga["tramo"].split("-")
        if len(extremos) != 2:
            continue
        piso = NOMBRE_PISO.get(viga["piso"], f"piso {viga['piso'].removeprefix('N')}")
        a, b = extremos
        alias[f"viga eje {viga['eje']} entre {a} y {b} {piso}"] = viga["elemento"]
        alias[f"viga eje {viga['eje']} {a}-{b} {piso}"] = viga["elemento"]
    return alias


def ejes_del_proyecto(arq) -> list[dict]:
    """[{tag, p0, p1}] en metros (XY de mundo), sin repetir el mismo eje por piso."""
    escala = ifcopenshell.util.unit.calculate_unit_scale(arq)
    ejes: dict[str, dict] = {}
    for grilla in arq.by_type("IfcGrid"):
        matriz = ifcopenshell.util.placement.get_local_placement(grilla.ObjectPlacement)
        for eje in [*grilla.UAxes, *grilla.VAxes]:
            if eje.AxisTag in ejes:
                continue
            curva = eje.AxisCurve
            puntos = (curva.Points.CoordList if curva.is_a("IfcIndexedPolyCurve")
                      else [p.Coordinates for p in curva.Points])
            mundo = [(matriz @ np.array([*p[:2], 0.0, 1.0]))[:2] * escala for p in (puntos[0], puntos[-1])]
            ejes[eje.AxisTag] = {"tag": eje.AxisTag, "p0": mundo[0], "p1": mundo[1]}
    return list(ejes.values())


def vigas_con_forma(est) -> list[tuple[str, np.ndarray]]:
    ajustes = ifcopenshell.geom.settings()
    ajustes.set("use-world-coords", True)
    it = ifcopenshell.geom.iterator(ajustes, est, multiprocessing.cpu_count(), include=est.by_type("IfcBeam"))
    vigas = []
    if it.initialize():
        while True:
            forma = it.get()
            vigas.append((forma.guid, np.asarray(forma.geometry.verts, dtype=float).reshape(-1, 3)))
            if not it.next():
                break
    return vigas


def linea_de(vertices: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """(centro XY, dirección XY unitaria, largo) por componentes principales."""
    xy = vertices[:, :2]
    centro = xy.mean(axis=0)
    _, _, ejes_pca = np.linalg.svd(xy - centro, full_matrices=False)
    direccion = ejes_pca[0]
    proyeccion = (xy - centro) @ direccion
    return centro, direccion, float(proyeccion.max() - proyeccion.min())


def distancia_a_eje(punto, eje) -> float:
    d = eje["p1"] - eje["p0"]
    d = d / np.linalg.norm(d)
    v = punto - eje["p0"]
    return float(abs(v[0] * d[1] - v[1] * d[0]))


def angulo(direccion, eje) -> float:
    d = eje["p1"] - eje["p0"]
    coseno = abs(float(np.dot(direccion, d / np.linalg.norm(d))))
    return float(np.degrees(np.arccos(min(1.0, coseno))))


def ubicar(centro, direccion, largo, ejes) -> dict | None:
    paralelos = [(distancia_a_eje(centro, e), e) for e in ejes if angulo(direccion, e) < PARALELO_MAX_GRADOS]
    paralelos = [p for p in paralelos if p[0] < DISTANCIA_EJE_MAX_M]
    if not paralelos:
        return None
    distancia, eje = min(paralelos, key=lambda p: p[0])
    cruzados = [e for e in ejes if angulo(direccion, e) > 90 - PARALELO_MAX_GRADOS]
    extremos = [centro - direccion * largo / 2, centro + direccion * largo / 2]
    tramo = sorted({min(cruzados, key=lambda e: distancia_a_eje(p, e))["tag"] for p in extremos}) if cruzados else []
    return {"eje": eje["tag"], "tramo": "-".join(tramo), "distancia_eje_m": round(distancia, 2)}


def main() -> None:
    modelos = ingesta.cargar()
    pisos = ingesta.tabla_pisos(modelos)
    ejes = ejes_del_proyecto(modelos["arquitectura"])
    indice = []
    for gid, vertices in vigas_con_forma(modelos["estructura"]):
        centro, direccion, largo = linea_de(vertices)
        ubicacion = ubicar(centro, direccion, largo, ejes)
        if not ubicacion:
            continue
        z_sup, z_inf = float(vertices[:, 2].max()), float(vertices[:, 2].min())
        indice.append({"elemento": gid, "tipo": "viga", **ubicacion,
                       "piso": ingesta.piso_de(z_inf, pisos),
                       "alto_m": round(z_sup - z_inf, 2), "largo_m": round(largo, 2)})
    indice.sort(key=lambda v: (v["piso"], v["eje"], v["tramo"]))
    SALIDA.write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    ALIAS.write_text(json.dumps(alias_de(indice), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(indice)} vigas ubicadas por eje en {SALIDA.relative_to(RAIZ)} ({len(ejes)} ejes)")


if __name__ == "__main__":
    main()
