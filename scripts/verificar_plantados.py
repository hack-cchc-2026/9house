"""Verifica que el motor detectó cada error plantado y dice en qué lugar quedó.

Lee data/errores_plantados.json y data/hallazgos.json (de scripts/detectar.py).
Sale con error si falta alguno. Uso: python scripts/verificar_plantados.py
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def main() -> None:
    errores = json.loads((RAIZ / "data/errores_plantados.json").read_text(encoding="utf-8"))
    hallazgos = json.loads((RAIZ / "data/hallazgos.json").read_text(encoding="utf-8"))
    faltan = []
    for error in errores:
        del_tipo = [h for h in hallazgos if h["tipo"] == error["tipo"]]
        propios = [h for h in del_tipo if error["elemento"] in h["elementos"]]
        if not propios:
            faltan.append(error)
            print(f"FALTA  {error['tipo']:20} {error['elemento']}")
            continue
        puesto = del_tipo.index(propios[0]) + 1
        print(f"OK     {error['tipo']:20} {propios[0]['id']}  {len(propios)} hallazgo(s), "
              f"puesto {puesto} de {len(del_tipo)} en su tipo, piso {propios[0]['piso']}")
    if faltan:
        sys.exit(f"{len(faltan)} error(es) plantado(s) sin detectar")
    print(f"OK: los {len(errores)} errores plantados aparecen en data/hallazgos.json")


if __name__ == "__main__":
    main()
