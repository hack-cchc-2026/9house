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


def _desplazar(modelo, elemento, dx_m: float, dy_m: float, dz_m: float) -> None:
    """Mueve el elemento (m, relativos al mundo). Base de las alternativas."""
    escala = ifcopenshell.util.unit.calculate_unit_scale(modelo)
    # ponytail: asume placement padre sin rotación, como _cambiar_cota.
    elemento.ObjectPlacement.RelativePlacement = ifcopenshell.util.element.copy_deep(
        modelo, elemento.ObjectPlacement.RelativePlacement)
    punto = elemento.ObjectPlacement.RelativePlacement.Location
    x, y, z = punto.Coordinates
    punto.Coordinates = (x + dx_m / escala, y + dy_m / escala, z + dz_m / escala)


APLICADORES = {"altura_m": _cambiar_altura, "cota_m": _cambiar_cota}


# Cache de los IFC ORIGINALES (nunca de copias de trabajo, que mutan).
# ponytail: ~1 GB de RAM con los tres modelos; para la demo en un server
# local sobra, y la segunda verificación baja de ~30 s a segundos.
_ABIERTOS: dict[str, ifcopenshell.file] = {}


def abrir(ruta: Path) -> ifcopenshell.file:
    clave = str(ruta)
    if clave not in _ABIERTOS:
        _ABIERTOS[clave] = ifcopenshell.open(clave)
    return _ABIERTOS[clave]


def localizar(gid: str, rutas: dict[str, Path]):
    """(especialidad, modelo abierto, elemento) del GlobalId, o LookupError."""
    for esp in sorted(rutas, key=lambda e: e != "estructura"):
        m = abrir(rutas[esp])
        try:
            return esp, m, m.by_guid(gid)
        except RuntimeError:
            continue
    raise LookupError(f"No existe el elemento {gid} en los modelos")


def copia_de_trabajo(ruta_original: Path, nombre: str) -> Path:
    """Copia del IFC en data/revisiones/ (carpeta propia de la app, gitignoreada;
    nunca el /tmp compartido del sistema, donde un nombre predecible permite
    symlinks de otros usuarios). El nombre lo pone el código, jamás el cliente.
    ponytail: un archivo vivo por nombre; si hace falta historial, se versiona aquí."""
    copia = ruta_revision(nombre)
    copia.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(ruta_original, copia)
    _ABIERTOS.pop(str(copia), None)  # la versión cacheada quedó vieja
    return copia


def ruta_revision(especialidad: str) -> Path:
    """Donde vive la revisión de una especialidad tras el último cambio."""
    return RAIZ / "data" / "revisiones" / f"{especialidad}.ifc"


def rutas_con_revision(hallazgo: dict, carpeta: Path | None = None) -> dict[str, Path]:
    """Los modelos contra los que se mide un hallazgo: el que nació de un
    cambio solo existe en la revisión, así que esa especialidad se lee de ahí."""
    rutas = rutas_modelos(carpeta)
    if hallazgo.get("origen_cambio"):
        for esp in rutas:
            if ruta_revision(esp).exists():
                rutas[esp] = ruta_revision(esp)
    return rutas


def candidatos_cerca(modelo, clases: list[str], lo, hi, margen: float = MARGEN_M,
                     excluir: set[str] = frozenset()) -> list:
    """Elementos de esas clases cuyo origen cae en la caja [lo, hi] ampliada."""
    escala = ifcopenshell.util.unit.calculate_unit_scale(modelo)
    cerca = []
    for clase in clases:
        for e in modelo.by_type(clase):
            if e.GlobalId in excluir:
                continue
            origen = ifcopenshell.util.placement.get_local_placement(e.ObjectPlacement)[:3, 3]
            origen_m = origen * escala
            if np.all(origen_m > lo - margen) and np.all(origen_m < hi + margen):
                cerca.append(e)
    return cerca


def choques_entre(modelo_a, elemento, grupos: list[tuple]) -> list[dict]:
    """Choques del elemento contra los grupos [(modelo, candidatos)...].
    Devuelve [{"gid": otro, "penetracion_m": x, "posicion": [x,y,z]}...]."""
    candidatos = [e for _, elems in grupos for e in elems]
    if not candidatos:
        return []
    ajustes = ifcopenshell.geom.settings()
    arbol = ifcopenshell.geom.tree(backend="opencascade.trianglebvh")
    for m, incluir in ((modelo_a, [elemento]), *grupos):
        if not incluir:
            continue
        it = ifcopenshell.geom.iterator(ajustes, m, multiprocessing.cpu_count(), include=incluir)
        if it.initialize():
            while True:
                arbol.add_element(it.get())
                if not it.next():
                    break
    choques, vistos = [], set()
    for res in arbol.clash_intersection_many([elemento], candidatos,
                                             tolerance=TOLERANCIA_M, check_all=True):
        gid_a, gid_b = res.a.get_argument(0), res.b.get_argument(0)
        if gid_a != elemento.GlobalId:
            gid_a, gid_b = gid_b, gid_a
        if gid_b in vistos:
            continue
        vistos.add(gid_b)
        choques.append({"gid": gid_b, "penetracion_m": round(abs(res.distance), 3),
                        "posicion": [round(float(v), 2) for v in res.p1]})
    choques.sort(key=lambda c: -c["penetracion_m"])
    return choques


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
    esp_cambio, _, _ = localizar(cambio["elementos"][0], rutas)

    copia = copia_de_trabajo(rutas[esp_cambio], esp_cambio)
    modelo = ifcopenshell.open(str(copia))
    elemento = modelo.by_guid(cambio["elementos"][0])
    APLICADORES[propiedad](modelo, elemento, float(cambio["valor"]))
    modelo.write(str(copia))
    _ABIERTOS.pop(str(copia), None)

    # Re-detección acotada: solo clima cerca de la caja del elemento cambiado
    lo, hi = _caja_elemento(modelo, elemento)
    clima = abrir(rutas["clima"])
    cerca = candidatos_cerca(clima, DUCTOS, lo, hi)
    choques = choques_entre(modelo, elemento, [(clima, cerca)])

    pisos = tabla_pisos({"estructura": modelo, "clima": clima})
    tipo = "losa_sin_pasada" if elemento.is_a("IfcSlab") else "viga_ducto"
    responsable = "estructura" if tipo == "losa_sin_pasada" else "clima"
    nuevos = [{
        "tipo": tipo, "severidad": "alta",
        "elementos": [elemento.GlobalId, c["gid"]],
        "especialidades": ["estructura", "clima"],
        "piso": piso_de(c["posicion"][2], pisos),
        "posicion": c["posicion"],
        "evidencia": {"penetracion_m": c["penetracion_m"]},
        "responsable": responsable, "estado": "propuesto",
        "origen_cambio": cambio.get("id", ""),
    } for c in choques]
    return nuevos, str(copia)
