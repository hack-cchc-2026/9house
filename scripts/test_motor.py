"""Pruebas mínimas del motor, sin geometría (rápidas, sin IFC).

Uso: python scripts/test_motor.py
Si existe data/hallazgos.json también lo valida contra el contrato.
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from jsonschema import Draft202012Validator

from backend.motor.ingesta import _nombre_piso, piso_de

# Nombres de piso de los tres modelos reales
assert _nombre_piso("Level_03") == "N3"
assert _nombre_piso("Level_02a_Parking") == "N2a"
assert _nombre_piso("03_Kerros") == "N3"
assert _nombre_piso("Basement") == "SS"
assert _nombre_piso("Vesikatto") == "Techo"
assert _nombre_piso("Sea Level") == "Sea Level"

# Asignación por cota (elevaciones reales del edificio de oficinas)
PISOS = [(51.7, "SS"), (55.5, "N1"), (59.7, "N2"), (63.65, "N3"), (67.6, "N4")]
assert piso_de(64.0, PISOS) == "N3"
assert piso_de(63.4, PISOS) == "N3"   # 30 cm de gracia bajo la losa
assert piso_de(56.0, PISOS) == "N1"
assert piso_de(10.0, PISOS) == "?"

# Si la detección ya corrió, el resultado debe cumplir el contrato
archivo = RAIZ / "data" / "hallazgos.json"
if archivo.exists():
    hallazgos = json.loads(archivo.read_text(encoding="utf-8"))
    esquema = json.loads((RAIZ / "contrato/hallazgo.schema.json").read_text(encoding="utf-8"))
    v = Draft202012Validator(esquema)
    ids = [h["id"] for h in hallazgos]
    assert len(ids) == len(set(ids)), "ids repetidos"
    orden = {"alta": 0, "media": 1, "baja": 2}
    sev = [orden[h["severidad"]] for h in hallazgos]
    assert sev == sorted(sev), "no está ordenado por severidad"
    for h in hallazgos:
        errs = list(v.iter_errors(h))
        assert not errs, f"{h['id']}: {errs[0].message}"
    print(f"OK data/hallazgos.json ({len(hallazgos)} hallazgos válidos)")
else:
    print("(data/hallazgos.json aún no existe; corre scripts/detectar.py)")

print("OK motor")
