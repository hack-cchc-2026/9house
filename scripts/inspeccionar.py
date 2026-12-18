"""Resume qué trae cada IFC: esquema, unidades, pisos y conteo de elementos clave.

Uso: python scripts/inspeccionar.py [carpeta]   (por defecto data/ifc/original)
"""
import sys
from pathlib import Path

import ifcopenshell
import ifcopenshell.util.unit

RAIZ = Path(__file__).resolve().parent.parent
TIPOS = ["IfcBeam", "IfcColumn", "IfcSlab", "IfcWall", "IfcCovering", "IfcDoor", "IfcWindow",
         "IfcDuctSegment", "IfcDuctFitting", "IfcPipeSegment", "IfcFlowTerminal"]


def resumir(p: Path):
    m = ifcopenshell.open(str(p))
    escala = ifcopenshell.util.unit.calculate_unit_scale(m)
    print(f"\n== {p.relative_to(RAIZ)}  ({p.stat().st_size / 1e6:.1f} MB)")
    print(f"   esquema {m.schema} · 1 unidad de largo = {escala} m")
    pisos = sorted(m.by_type("IfcBuildingStorey"), key=lambda s: (s.Elevation or 0))
    for s in pisos:
        print(f"   piso {s.Name!r:20} elevación {(s.Elevation or 0) * escala:.2f} m")
    for t in TIPOS:
        try:
            n = len(m.by_type(t))
        except RuntimeError:
            n = 0
        if n:
            print(f"   {t:16} {n}")


def main():
    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "data" / "ifc" / "original"
    archivos = sorted(carpeta.rglob("*.ifc"))
    if not archivos:
        sys.exit(f"No hay IFC en {carpeta}. Corre primero scripts/descargar_datos.py")
    for p in archivos:
        resumir(p)


if __name__ == "__main__":
    main()
