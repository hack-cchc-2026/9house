"""Fase 9 sin red: el comparador mide contra el IFC real, y el endpoint
usa un lector falso (la lectura con el modelo se prueba aparte, con llave)."""
import os

os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_KEY"] = ""
os.environ["API_KEY"] = ""

from fastapi.testclient import TestClient  # noqa: E402

import backend.app as api  # noqa: E402
from backend.agentes import lector_laminas  # noqa: E402
from backend.motor.laminas import comparar  # noqa: E402
from scripts.generar_laminas import PLANTADOS, filas_desde_ifc  # noqa: E402


def test_comparador_fiel_y_plantado():
    filas = filas_desde_ifc()
    assert comparar(filas, "L-ARQ-001.pdf") == []
    alteradas = [dict(f) for f in filas]
    for i, (campo, delta) in PLANTADOS.items():
        alteradas[i][campo] += delta
    hallazgos = comparar(alteradas, "L-ARQ-002.pdf")
    assert len(hallazgos) == len(PLANTADOS)
    for h in hallazgos:
        assert h["tipo"] == "vano_distinto" and h["responsable"] == "arquitectura"
        e = h["evidencia"]
        assert e["lamina"] == "L-ARQ-002.pdf" and e["lamina_mm"] != e["modelo_mm"]


def test_endpoint_numera_y_no_duplica(monkeypatch):
    filas = filas_desde_ifc()
    alteradas = [dict(f) for f in filas]
    for i, (campo, delta) in PLANTADOS.items():
        alteradas[i][campo] += delta
    monkeypatch.setattr(lector_laminas, "leer", lambda ruta: alteradas)

    c = TestClient(api.app)
    r = c.post("/laminas/analizar", json={"lamina": "L-ARQ-002.pdf"})
    assert r.status_code == 200
    d = r.json()
    assert d["vanos_leidos"] == len(filas)
    ids = [h["id"] for h in d["hallazgos"]]
    assert len(ids) == len(PLANTADOS) and all(i.startswith("H-") for i in ids)
    # Segunda pasada: la misma lámina no duplica
    r2 = c.post("/laminas/analizar", json={"lamina": "L-ARQ-002.pdf"})
    assert r2.json()["hallazgos"] == []
    # Ruta rara: no sale de data/laminas
    assert c.post("/laminas/analizar", json={"lamina": "../.env"}).status_code == 404
