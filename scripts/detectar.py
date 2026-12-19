"""Corre la detección del motor y deja data/hallazgos.json y data/proyecto.json.

La detección pesada corre offline (la API solo sirve los resultados).
Uso: python scripts/detectar.py [carpeta_ifc]
"""
import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from jsonschema import Draft202012Validator

from backend.motor import choques, ingesta, reglas


def main():
    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else ingesta.carpeta_modelos()
    print(f"Modelos de {carpeta}")
    t0 = time.time()
    modelos = ingesta.cargar(carpeta)
    print("  especialidades:", ", ".join(modelos))
    pisos = ingesta.tabla_pisos(modelos)
    hallazgos = choques.ordenar_y_numerar(
        choques.detectar(modelos) + reglas.detectar(modelos, pisos))
    print(f"Detección en {time.time() - t0:.0f} s · {len(hallazgos)} hallazgos")

    esquema = json.loads((RAIZ / "contrato/hallazgo.schema.json").read_text(encoding="utf-8"))
    validador = Draft202012Validator(esquema)
    for h in hallazgos:
        errores = list(validador.iter_errors(h))
        if errores:
            sys.exit(f"{h['id']} no valida contra el contrato: {errores[0].message}")

    (RAIZ / "data/hallazgos.json").write_text(
        json.dumps(hallazgos, ensure_ascii=False, indent=1), encoding="utf-8")

    pisos = ingesta.tabla_pisos(modelos)
    proyecto = {
        "nombre": "BIM4LCA oficinas (hormigón)",
        "carpeta": str(carpeta.relative_to(RAIZ)),
        "pisos": [n for _, n in pisos],
        "especialidades": {
            esp: {c: len(m.by_type(c)) for c in choques.TIPOS_POR_ESPECIALIDAD[esp]
                  if m.by_type(c)}
            for esp, m in modelos.items()
        },
        "modelos": [{"especialidad": esp, "url": f"/modelos/{esp}.glb"}
                    for esp in sorted(modelos)
                    if (RAIZ / "web/public/modelos" / f"{esp}.glb").exists()],
        "indice": "/modelos/indice.json",
    }
    (RAIZ / "data/proyecto.json").write_text(
        json.dumps(proyecto, ensure_ascii=False, indent=1), encoding="utf-8")

    por_tipo = {}
    for h in hallazgos:
        por_tipo[h["tipo"]] = por_tipo.get(h["tipo"], 0) + 1
    for t, n in sorted(por_tipo.items()):
        print(f"  {t:20} {n}")
    print("Escrito data/hallazgos.json y data/proyecto.json")


if __name__ == "__main__":
    main()
