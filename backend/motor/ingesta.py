"""Carga de los IFC de oficinas y asignación de piso por cota.

El IFC de estructura trae un solo piso "Unknown", así que el piso de un
hallazgo se deduce por la cota Z contra la tabla de pisos de arquitectura.
"""
from __future__ import annotations

import re
from pathlib import Path

import ifcopenshell
import ifcopenshell.util.unit

RAIZ = Path(__file__).resolve().parent.parent.parent
PREFIJOS = {"ARK": "arquitectura", "STRUC": "estructura", "HVAC": "clima"}
NOMBRES_PISO = {"Basement": "SS", "Foundation": "Fundación", "Roof": "Techo",
                "00_Kellari": "SS", "Vesikatto": "Techo"}


def carpeta_modelos() -> Path:
    """data/ifc/demo si ya tiene IFC (errores plantados); si no, los originales."""
    demo = RAIZ / "data" / "ifc" / "demo"
    if any(demo.rglob("*.ifc")):
        return demo
    return RAIZ / "data" / "ifc" / "original"


def rutas_modelos(carpeta: Path | None = None) -> dict[str, Path]:
    """{especialidad: ruta del IFC} del edificio de oficinas (variante hormigón)."""
    carpeta = carpeta or carpeta_modelos()
    rutas: dict[str, list[Path]] = {}
    for p in sorted(carpeta.rglob("*.ifc")):
        esp = PREFIJOS.get(p.name.split("_")[0])
        if esp:
            rutas.setdefault(esp, []).append(p)
    if not rutas:
        raise FileNotFoundError(f"No hay IFC con prefijo ARK/STRUC/HVAC en {carpeta}")

    def puntaje(p: Path) -> int:
        # "Revit" desempata entre las exportaciones Archicad y Revit del mismo edificio
        return sum(m in p.name for m in ("Office", "Concrete", "BuildingPermit", "Revit"))

    return {esp: max(archivos, key=puntaje) for esp, archivos in rutas.items()}


def cargar(carpeta: Path | None = None) -> dict[str, ifcopenshell.file]:
    """{especialidad: modelo abierto}."""
    return {esp: ifcopenshell.open(str(ruta))
            for esp, ruta in rutas_modelos(carpeta).items()}


def _nombre_piso(crudo: str) -> str:
    if crudo in NOMBRES_PISO:
        return NOMBRES_PISO[crudo]
    m = re.match(r"Level_(\d+)([a-z]?)", crudo) or re.match(r"0?(\d+)_Kerros", crudo)
    if m:
        sufijo = m.group(2) if m.lastindex and m.lastindex > 1 else ""
        return f"N{int(m.group(1))}{sufijo}"
    return crudo


def tabla_pisos(modelos: dict[str, ifcopenshell.file]) -> list[tuple[float, str]]:
    """[(elevación_m, nombre)] ordenada, del modelo que más pisos declara."""
    mejor: list[tuple[float, str]] = []
    for m in modelos.values():
        escala = ifcopenshell.util.unit.calculate_unit_scale(m)
        pisos = sorted((float(s.Elevation or 0) * escala, _nombre_piso(s.Name or "?"))
                       for s in m.by_type("IfcBuildingStorey"))
        if len(pisos) > len(mejor):
            mejor = pisos
    return mejor


def piso_de(z_m: float, pisos: list[tuple[float, str]]) -> str:
    """Nombre del último piso cuya elevación queda bajo la cota (con 30 cm de gracia)."""
    nombre = "?"
    for elev, n in pisos:
        if z_m >= elev - 0.3:
            nombre = n
    return nombre
