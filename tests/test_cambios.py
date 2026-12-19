"""POST /cambios de punta a punta sobre los modelos reales.

Necesita los IFC en data/ifc (no están en el repo): sin ellos se salta,
así la suite del equipo corre en cualquier máquina.
"""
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


def test_cambio_de_altura_genera_hallazgos_nuevos():
    from fastapi.testclient import TestClient
    from jsonschema import Draft202012Validator

    from backend.app import app
    from backend.motor import cambios, ingesta

    cliente = TestClient(app)
    hallazgos = json.loads((RAIZ / "data" / "hallazgos.json").read_text())
    total_antes = len(cliente.get("/hallazgos").json())

    # La holgura más estrecha: una viga a milímetros de un ducto
    holgura = min((h for h in hallazgos if h["tipo"] == "holgura_mantencion"),
                  key=lambda h: h["evidencia"]["distancia_m"])
    viga, ducto = holgura["elementos"]
    est = ingesta.cargar()["estructura"]
    alto = cambios.alto_seccion(est, est.by_guid(viga))
    assert alto and alto > 0

    valor = round(alto + holgura["evidencia"]["distancia_m"] + 0.05, 2)
    r = cliente.post("/cambios", json={
        "origen": "web", "autor": "estructura",
        "texto": f"Prueba: viga a {valor} m de alto",
        "elementos": [viga], "propiedad": "altura_m", "valor": valor,
        "revision": "estructura-PRUEBA"})
    assert r.status_code == 200, r.text
    datos = r.json()

    # Agrandarla hacia abajo tiene que alcanzar ese ducto
    assert any(ducto in h["elementos"] for h in datos["hallazgos"])
    assert datos["afectados"] == ["clima"]
    assert datos["cambio"]["hallazgos_generados"] == [h["id"] for h in datos["hallazgos"]]

    # Los nuevos cumplen el contrato y quedaron guardados con ids correlativos
    esquema = Draft202012Validator(json.loads(
        (RAIZ / "contrato" / "hallazgo.schema.json").read_text()))
    for h in datos["hallazgos"]:
        esquema.validate(h)
    assert len(cliente.get("/hallazgos").json()) == total_antes + len(datos["hallazgos"])
    # /cambios registra el cambio y además avisa a los afectados (canal WhatsApp)
    tipos = [e["tipo"] for e in cliente.get("/eventos").json()]
    assert "cambio_aplicado" in tipos
    assert "aviso_enviado" in tipos

    # Un cambio inválido se rechaza con el motivo
    assert cliente.post("/cambios", json={"origen": "web"}).status_code == 422


def test_alternativa_de_un_choque_nuevo_se_verifica_contra_la_revision():
    """El choque que nace de un cambio solo existe en la revisión: verificar
    contra el modelo original daría "resuelve" con cualquier movimiento."""
    from fastapi.testclient import TestClient

    from backend.app import app

    cliente = TestClient(app)
    cambio = json.loads((RAIZ / "data" / "cambio_demo.json").read_text())
    cambio = {k: cambio[k] for k in ("origen", "autor", "texto", "elementos",
                                     "propiedad", "valor", "revision")}
    r = cliente.post("/cambios", json=cambio)
    assert r.status_code == 200, r.text
    h = max(r.json()["hallazgos"], key=lambda x: x["evidencia"]["penetracion_m"])
    assert h["evidencia"]["penetracion_m"] > 0.2

    # Bajar el ducto 5 mm no despeja una viga que ahora cuelga decenas de cm
    r = cliente.post(f"/hallazgos/{h['id']}/verificar",
                     json={"accion": "desviar_ducto", "parametros": {"dz_m": -0.005}})
    assert r.status_code == 200, r.text
    assert r.json()["resuelve"] is False

    # El dz que calcula el motor sí lo despeja, medido sobre la revisión
    r = cliente.post(f"/hallazgos/{h['id']}/verificar", json={"accion": "desviar_ducto"})
    d = r.json()
    assert d["resuelve"] is True and d["parametros"]["dz_m"] < -0.2
