"""Valida todos los ejemplos de contrato/ejemplos contra sus esquemas."""
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

RAIZ = Path(__file__).resolve().parent.parent
esquemas = {
    "hallazgo": json.loads((RAIZ / "contrato/hallazgo.schema.json").read_text(encoding="utf-8")),
    "cambio": json.loads((RAIZ / "contrato/cambio.schema.json").read_text(encoding="utf-8")),
}
errores = 0
for f in sorted((RAIZ / "contrato/ejemplos").glob("*.json")):
    tipo = f.name.split("_")[0]
    v = Draft202012Validator(esquemas[tipo])
    errs = list(v.iter_errors(json.loads(f.read_text(encoding="utf-8"))))
    print(("OK   " if not errs else "FALLA"), f.name)
    for e in errs:
        print("      ", e.message)
    errores += len(errs)
sys.exit(1 if errores else 0)
