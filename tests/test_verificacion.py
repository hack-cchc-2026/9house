"""POST /hallazgos/{id}/verificar sobre los modelos reales (se salta sin IFC)."""
import json
import os
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_KEY"] = ""
os.environ["API_KEY"] = ""

pytestmark = pytest.mark.skipif(
    not any((RAIZ / "data" / "ifc").rglob("*.ifc")) if (RAIZ / "data" / "ifc").exists() else True,
    reason="sin IFC en data/ifc")


def test_desviar_ducto_resuelve_sin_choques_nuevos():
    from fastapi.testclient import TestClient

    from backend.app import app

    cliente = TestClient(app)
    hallazgos = json.loads((RAIZ / "data" / "hallazgos.json").read_text())
    # El viga_ducto de menor penetración: desviar el ducto bajo la viga
    # (dz lo calcula el motor) debe dejar cero choques nuevos.
    h = min((x for x in hallazgos if x["tipo"] == "viga_ducto"),
            key=lambda x: x["evidencia"]["penetracion_m"])

    r = cliente.post(f"/hallazgos/{h['id']}/verificar", json={"accion": "desviar_ducto"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["resuelve"] is True
    assert d["choques_nuevos"] == 0
    # El signo del dz depende del caso (una viga inclinada puede pedir subirlo);
    # lo invariante es que el motor calculó un desplazamiento y que verificó.
    assert d["parametros"]["dz_m"] != 0

    # Fase 7: la alternativa trae su costo, medido del modelo (ml × precio)
    assert d["costo"]["codigo"] == "DUC-DES" and d["costo"]["unidad"] == "ml"
    assert d["costo"]["costo_clp"] == round(d["costo"]["cantidad"] * d["costo"]["precio_unitario_clp"])
    assert d["costo"]["costo_clp"] > 0
    assert len(cliente.get("/precios").json()) >= 6

    # Quedó guardada en el hallazgo y re-verificar no duplica ni renombra
    alts = cliente.get("/hallazgos").json()
    alts = next(x for x in alts if x["id"] == h["id"])["alternativas"]
    assert [a["id"] for a in alts] == ["A1"]
    assert alts[0]["costo_clp"] == d["costo"]["costo_clp"]
    cliente.post(f"/hallazgos/{h['id']}/verificar", json={"accion": "desviar_ducto"})
    alts = next(x for x in cliente.get("/hallazgos").json() if x["id"] == h["id"])["alternativas"]
    assert [a["id"] for a in alts] == ["A1"]
    assert cliente.get("/eventos").json()[0]["tipo"] == "alternativa_verificada"

    # Lo que toca estructura no se verifica: va al calculista
    r = cliente.post(f"/hallazgos/{h['id']}/verificar",
                     json={"accion": "pasada_con_refuerzo"})
    assert r.status_code == 422 and "calculista" in r.json()["detail"]

    assert cliente.post("/hallazgos/H-999999/verificar",
                        json={"accion": "subir_ducto"}).status_code == 404
