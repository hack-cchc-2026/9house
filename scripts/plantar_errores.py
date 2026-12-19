"""Copia los IFC originales a data/ifc/demo/ y planta un error claro de cada tipo.

Los errores se declaran en data/errores_plantados.json (qué elemento, qué cambio y
qué debe detectar el motor). Clima no se modifica: se enlaza el original para no
duplicar 330 MB. Los IFC de demo no van a git; se regeneran con este script.

Uso: python scripts/plantar_errores.py
Después: python scripts/detectar.py && python scripts/verificar_plantados.py
"""
from __future__ import annotations

import json
import multiprocessing
import os
import shutil
import sys
from pathlib import Path

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element
import ifcopenshell.util.placement
import ifcopenshell.util.unit
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from backend.motor import ingesta  # noqa: E402
from backend.motor.cambios import candidatos_cerca  # noqa: E402
from backend.motor.choques import DUCTOS  # noqa: E402

ORIGEN = RAIZ / "data" / "ifc" / "original"
DEMO = RAIZ / "data" / "ifc" / "demo"
DECLARACION = RAIZ / "data" / "errores_plantados.json"
HOLGURA_OBJETIVO_M = 0.05  # bajo el mínimo de 0,10 m, sin llegar a chocar


def mover_en_mundo(modelo, elemento, delta_m) -> None:
    """Traslada el elemento delta_m (x, y, z en metros, ejes del mundo).

    El edificio está girado: el delta se pasa al sistema del placement padre.
    Se clona el placement relativo por si otro elemento lo comparte."""
    escala = ifcopenshell.util.unit.calculate_unit_scale(modelo)
    local = elemento.ObjectPlacement
    padre = local.PlacementRelTo
    rot = (ifcopenshell.util.placement.get_local_placement(padre)[:3, :3]
           if padre else np.eye(3))
    delta_local = rot.T @ (np.asarray(delta_m, dtype=float) / escala)
    local.RelativePlacement = ifcopenshell.util.element.copy_deep(modelo, local.RelativePlacement)
    punto = local.RelativePlacement.Location
    punto.Coordinates = tuple(float(c) for c in np.asarray(punto.Coordinates) + delta_local)


def distancia_minima(modelo_a, elemento, modelo_b, candidatos, radio_m: float) -> float | None:
    """Menor distancia (m) entre el elemento y los candidatos, buscando hasta radio_m."""
    if not candidatos:
        return None
    ajustes = ifcopenshell.geom.settings()
    arbol = ifcopenshell.geom.tree(backend="opencascade.trianglebvh")
    for modelo, incluir in ((modelo_a, [elemento]), (modelo_b, candidatos)):
        it = ifcopenshell.geom.iterator(ajustes, modelo, multiprocessing.cpu_count(), include=incluir)
        if it.initialize():
            while True:
                arbol.add_element(it.get())
                if not it.next():
                    break
    distancias = [abs(r.distance) for r in arbol.clash_clearance_many([elemento], candidatos, clearance=radio_m)]
    return min(distancias) if distancias else None


def caja(elemento):
    ajustes = ifcopenshell.geom.settings()
    ajustes.set("use-world-coords", True)
    v = np.asarray(ifcopenshell.geom.create_shape(ajustes, elemento).geometry.verts).reshape(-1, 3)
    return v.min(axis=0), v.max(axis=0)


def aplicar(error: dict, modelos: dict, clima) -> str:
    """Aplica un error declarado y devuelve la descripción de lo que se hizo."""
    modelo = modelos[error["especialidad"]]
    elemento = modelo.by_guid(error["elemento"])
    accion = error["accion"]
    if accion == "mover":
        mover_en_mundo(modelo, elemento, error["delta_m"])
        return f"movido {error['delta_m']} m"
    if accion == "ancho_ventana":
        escala = ifcopenshell.util.unit.calculate_unit_scale(modelo)
        antes = float(elemento.OverallWidth) * escala
        elemento.OverallWidth = error["ancho_m"] / escala
        return f"ancho {antes:.2f} m -> {error['ancho_m']:.2f} m"
    if accion == "acercar_a_ductos":
        lo, hi = caja(elemento)
        cerca = candidatos_cerca(clima, DUCTOS, lo, hi, margen=3.0)
        actual = distancia_minima(modelo, elemento, clima, cerca, radio_m=1.0)
        if actual is None or actual <= HOLGURA_OBJETIVO_M:
            raise ValueError(f"{elemento.GlobalId}: sin ductos a menos de 1 m o ya muy cerca ({actual})")
        bajar = actual - HOLGURA_OBJETIVO_M
        mover_en_mundo(modelo, elemento, [0, 0, -bajar])
        return f"bajado {bajar:.3f} m (quedaba a {actual:.3f} m del ducto)"
    raise ValueError(f"Acción desconocida: {accion}")


def enlazar_o_copiar(origen: Path, destino: Path) -> None:
    destino.unlink(missing_ok=True)
    try:
        os.link(origen, destino)
    except OSError:
        shutil.copy(origen, destino)


def main() -> None:
    errores = json.loads(DECLARACION.read_text(encoding="utf-8"))
    rutas = ingesta.rutas_modelos(ORIGEN)
    DEMO.mkdir(parents=True, exist_ok=True)
    for viejo in DEMO.glob("*.ifc"):
        viejo.unlink()

    tocadas = {e["especialidad"] for e in errores}
    if "clima" in tocadas:
        sys.exit("Este script no modifica clima (330 MB); planta en arquitectura o estructura")
    modelos = {esp: ifcopenshell.open(str(rutas[esp])) for esp in sorted(tocadas)}
    clima = ifcopenshell.open(str(rutas["clima"]))

    for error in errores:
        print(f"{error['tipo']:20} {error['elemento']}  {aplicar(error, modelos, clima)}")

    for esp, ruta in rutas.items():
        destino = DEMO / ruta.name
        if esp in modelos:
            modelos[esp].write(str(destino))
        else:
            enlazar_o_copiar(ruta, destino)
        print(f"Escrito {destino.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
