"""Exporta cada especialidad a un .glb liviano para el visor web.

Cada elemento es un nodo cuyo nombre es su GlobalId: el visor resalta los
elementos de un hallazgo buscando el nodo por nombre. También deja
data/modelos/indice.json (GlobalId → especialidad, clase, piso) para tooltips.

Uso: python scripts/exportar_glb.py [carpeta_ifc]
"""
import json
import multiprocessing
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import ifcopenshell.geom
import numpy as np
import trimesh

from backend.motor import ingesta
from backend.motor.choques import TIPOS_POR_ESPECIALIDAD

SALIDA = RAIZ / "web" / "public" / "modelos"  # Vercel los sirve como estáticos
# Para el visor, arquitectura también muestra puertas y ventanas (contexto)
TIPOS_VISOR = {**TIPOS_POR_ESPECIALIDAD,
               "arquitectura": TIPOS_POR_ESPECIALIDAD["arquitectura"] + ["IfcDoor", "IfcWindow"]}


def exportar(esp: str, modelo, pisos) -> dict[str, dict]:
    ajustes = ifcopenshell.geom.settings()
    ajustes.set("use-world-coords", True)
    elementos = [e for c in TIPOS_VISOR[esp] for e in modelo.by_type(c)]
    if not elementos:
        return {}
    it = ifcopenshell.geom.iterator(ajustes, modelo, multiprocessing.cpu_count(),
                                    include=elementos)
    escena = trimesh.Scene()
    indice: dict[str, dict] = {}
    if not it.initialize():
        return {}
    while True:
        forma = it.get()
        verts = np.asarray(forma.geometry.verts, dtype=np.float32).reshape(-1, 3)
        caras = np.asarray(forma.geometry.faces, dtype=np.int64).reshape(-1, 3)
        if len(caras):
            malla = trimesh.Trimesh(verts, caras, process=False)
            escena.add_geometry(malla, node_name=forma.guid, geom_name=forma.guid)
            indice[forma.guid] = {"especialidad": esp, "clase": forma.type,
                                  "piso": ingesta.piso_de(float(verts[:, 2].min()), pisos)}
        if not it.next():
            break
    ruta = SALIDA / f"{esp}.glb"
    escena.export(str(ruta))
    print(f"  {esp}: {len(indice)} elementos → {ruta.name} ({ruta.stat().st_size / 1e6:.1f} MB)")
    return indice


def main():
    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else ingesta.carpeta_modelos()
    SALIDA.mkdir(parents=True, exist_ok=True)
    print(f"Modelos de {carpeta}")
    modelos = ingesta.cargar(carpeta)
    pisos = ingesta.tabla_pisos(modelos)
    t0 = time.time()
    indice: dict[str, dict] = {}
    for esp, modelo in modelos.items():
        indice.update(exportar(esp, modelo, pisos))
    (SALIDA / "indice.json").write_text(json.dumps(indice, ensure_ascii=False),
                                        encoding="utf-8")
    print(f"Listo en {time.time() - t0:.0f} s · índice con {len(indice)} elementos")


if __name__ == "__main__":
    main()
