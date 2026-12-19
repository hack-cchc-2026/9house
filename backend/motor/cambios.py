"""Aplica un cambio del contrato en una COPIA del IFC y re-detecta lo cercano.

Nunca toca los IFC de data/: la revisión vive en un directorio temporal.
Solo re-detecta contra los elementos de clima cercanos (caja envolvente
ampliada), para que el cambio en vivo tome segundos y no minutos.

Propiedades soportadas (catálogo cerrado de la demo):
- altura_m: nueva altura de la sección (viga): escala el perfil en su eje
  vertical manteniendo el borde superior fijo (la viga cuelga de la losa).
- cota_m: nueva cota mundial (m) del origen del elemento (lo sube o baja).
"""
from __future__ import annotations

import multiprocessing
import shutil
import tempfile
from pathlib import Path

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element
import ifcopenshell.util.placement
import ifcopenshell.util.unit
import numpy as np

from .choques import DUCTOS
from .ingesta import RAIZ, piso_de, rutas_modelos, tabla_pisos

MARGEN_M = 5.0  # radio de la re-detección acotada
TOLERANCIA_M = 0.01


def _perfil_puntos(perfil):
    """Los IfcCartesianPoint del contorno de un perfil arbitrario."""
    curva = perfil.OuterCurve
    if curva.is_a("IfcPolyline"):
        return list(curva.Points)
    raise ValueError(f"Perfil {curva.is_a()} no soportado")


def _cambiar_altura(modelo, elemento, altura_m: float) -> None:
    escala = ifcopenshell.util.unit.calculate_unit_scale(modelo)
    objetivo = altura_m / escala  # a unidades del modelo (mm)
    # Las vigas del mismo tipo COMPARTEN perfil y puntos: sin clonar la
    # representación, cambiar una viga cambiaría las ~50 hermanas.
    elemento.Representation = ifcopenshell.util.element.copy_deep(
        modelo, elemento.Representation)
    for rep in elemento.Representation.Representations:
        for item in rep.Items:
            if not item.is_a("IfcExtrudedAreaSolid"):
                continue
            perfil = item.SweptArea
            if perfil.is_a("IfcRectangleProfileDef"):
                perfil.YDim = objetivo
                return
            if perfil.is_a("IfcIShapeProfileDef"):
                perfil.OverallDepth = objetivo
                return
            if perfil.is_a("IfcArbitraryClosedProfileDef"):
                # El eje Y del perfil es la vertical de la sección en estas vigas
                # (extrusión a lo largo del eje de la viga). Se mantiene el borde
                # superior fijo: la viga cuelga de la losa.
                # la polilínea repite la misma ENTIDAD de punto al cerrar:
                # sin dedupe (por id IFC, no id Python) se escalaría dos veces
                puntos = list({p.id(): p for p in _perfil_puntos(perfil)}.values())
                ys = [p.Coordinates[1] for p in puntos]
                y_max, alto = max(ys), max(ys) - min(ys)
                if alto <= 0:
                    raise ValueError("Perfil sin alto")
                factor = objetivo / alto
                for p in puntos:
                    x, y = p.Coordinates[0], p.Coordinates[1]
                    p.Coordinates = (x, y_max - (y_max - y) * factor)
                return
    raise ValueError("El elemento no tiene una extrusión editable")


def _cambiar_cota(modelo, elemento, cota_m: float) -> None:
    escala = ifcopenshell.util.unit.calculate_unit_scale(modelo)
    mundo = ifcopenshell.util.placement.get_local_placement(elemento.ObjectPlacement)
    dz = cota_m / escala - mundo[2, 3]
    # ponytail: asume que el placement padre no rota (cierto en estos modelos);
    # si rotara, habría que transformar dz al sistema local.
    # Se clona el placement local por si se comparte con otros elementos
    # (sin seguir PlacementRelTo, que es la cadena del piso).
    elemento.ObjectPlacement.RelativePlacement = ifcopenshell.util.element.copy_deep(
        modelo, elemento.ObjectPlacement.RelativePlacement)
    punto = elemento.ObjectPlacement.RelativePlacement.Location
    x, y, z = punto.Coordinates
    punto.Coordinates = (x, y, z + dz)


APLICADORES = {"altura_m": _cambiar_altura, "cota_m": _cambiar_cota}


def alto_seccion(modelo, elemento) -> float | None:
    """Alto actual de la sección (m), leído del perfil. None si no es editable."""
    escala = ifcopenshell.util.unit.calculate_unit_scale(modelo)
    for rep in elemento.Representation.Representations:
        for item in rep.Items:
            if not item.is_a("IfcExtrudedAreaSolid"):
                continue
            perfil = item.SweptArea
            if perfil.is_a("IfcRectangleProfileDef"):
                return float(perfil.YDim) * escala
            if perfil.is_a("IfcIShapeProfileDef"):
                return float(perfil.OverallDepth) * escala
            if perfil.is_a("IfcArbitraryClosedProfileDef"):
                try:
                    ys = [p.Coordinates[1] for p in _perfil_puntos(perfil)]
                except ValueError:
                    return None
                return (max(ys) - min(ys)) * escala
    return None


def _caja_elemento(modelo, elemento):
    ajustes = ifcopenshell.geom.settings()
    ajustes.set("use-world-coords", True)
    forma = ifcopenshell.geom.create_shape(ajustes, elemento)
    v = np.asarray(forma.geometry.verts, dtype=np.float64).reshape(-1, 3)
    return v.min(axis=0), v.max(axis=0)


def aplicar(cambio: dict, carpeta: Path | None = None) -> tuple[list[dict], str]:
    """Aplica el cambio en una copia y devuelve (hallazgos nuevos sin id, ruta copia)."""
    propiedad = cambio["propiedad"]
    if propiedad not in APLICADORES:
        raise ValueError(f"Propiedad {propiedad!r} fuera del catálogo {sorted(APLICADORES)}")
    rutas = rutas_modelos(carpeta)

    # ¿En qué especialidad vive el elemento? (estructura primero: el caso típico)
    elemento = esp_cambio = modelo = None
    for esp in sorted(rutas, key=lambda e: e != "estructura"):
        ruta = rutas[esp]
        m = ifcopenshell.open(str(ruta))
        try:
            elemento = m.by_guid(cambio["elementos"][0])
            esp_cambio, modelo = esp, m
            break
        except RuntimeError:
            continue
    if elemento is None:
        raise LookupError(f"No existe el elemento {cambio['elementos'][0]} en los modelos")

    # Copia de la revisión: UN archivo fijo por especialidad en una carpeta
    # propia de la app (gitignoreada), no en el /tmp compartido del sistema
    # (nombre predecible = symlink de otro usuario). El nombre lo pone el
    # sistema: el texto del cliente, como "revision", jamás toca la ruta.
    # ponytail: una revisión viva a la vez; si fase 6 necesita historial,
    # se versiona aquí.
    carpeta_rev = RAIZ / "data" / "revisiones"
    carpeta_rev.mkdir(parents=True, exist_ok=True)
    copia = carpeta_rev / f"{esp_cambio}.ifc"
    shutil.copy(rutas[esp_cambio], copia)
    modelo = ifcopenshell.open(str(copia))
    elemento = modelo.by_guid(cambio["elementos"][0])
    APLICADORES[propiedad](modelo, elemento, float(cambio["valor"]))
    modelo.write(str(copia))

    # Re-detección acotada: solo clima cerca de la caja del elemento cambiado
    lo, hi = _caja_elemento(modelo, elemento)
    clima = ifcopenshell.open(str(rutas["clima"]))
    escala_clima = ifcopenshell.util.unit.calculate_unit_scale(clima)
    candidatos = []
    for clase in DUCTOS:
        for d in clima.by_type(clase):
            origen = ifcopenshell.util.placement.get_local_placement(d.ObjectPlacement)[:3, 3]
            origen_m = origen * escala_clima
            if np.all(origen_m > lo - MARGEN_M) and np.all(origen_m < hi + MARGEN_M):
                candidatos.append(d)
    if not candidatos:
        return [], str(copia)

    ajustes = ifcopenshell.geom.settings()
    arbol = ifcopenshell.geom.tree(backend="opencascade.trianglebvh")
    for m, incluir in ((modelo, [elemento]), (clima, candidatos)):
        it = ifcopenshell.geom.iterator(ajustes, m, multiprocessing.cpu_count(), include=incluir)
        if it.initialize():
            while True:
                arbol.add_element(it.get())
                if not it.next():
                    break

    pisos = tabla_pisos({"estructura": modelo, "clima": clima})
    tipo = "losa_sin_pasada" if elemento.is_a("IfcSlab") else "viga_ducto"
    responsable = "estructura" if tipo == "losa_sin_pasada" else "clima"
    nuevos, vistos = [], set()
    for res in arbol.clash_intersection_many([elemento], candidatos,
                                             tolerance=TOLERANCIA_M, check_all=True):
        gid_a, gid_b = res.a.get_argument(0), res.b.get_argument(0)
        if gid_a != elemento.GlobalId:
            gid_a, gid_b = gid_b, gid_a
        if gid_b in vistos:
            continue
        vistos.add(gid_b)
        nuevos.append({
            "tipo": tipo, "severidad": "alta",
            "elementos": [gid_a, gid_b],
            "especialidades": ["estructura", "clima"],
            "piso": piso_de(res.p1[2], pisos),
            "posicion": [round(float(v), 2) for v in res.p1],
            "evidencia": {"penetracion_m": round(abs(res.distance), 3)},
            "responsable": responsable, "estado": "propuesto",
            "origen_cambio": cambio.get("id", ""),
        })
    nuevos.sort(key=lambda h: -h["evidencia"]["penetracion_m"])
    return nuevos, str(copia)
