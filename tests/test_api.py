"""Pruebas mínimas de la API (modo memoria, sin Supabase)."""
import os

import pytest
from fastapi.testclient import TestClient

# Vacías (no borradas): load_dotenv no pisa variables ya definidas, así las
# pruebas corren en memoria aunque exista un .env con llaves reales.
os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_KEY"] = ""
os.environ["API_KEY"] = ""  # sin llave: los endpoints quedan abiertos para probar

from backend.app import app  # noqa: E402

ORDEN_SEVERIDAD = {"alta": 0, "media": 1, "baja": 2}


@pytest.fixture()
def cliente():
    return TestClient(app)


def test_health_responde(cliente):
    r = cliente.get("/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_hallazgos_ordenados_por_severidad(cliente):
    hallazgos = cliente.get("/hallazgos").json()
    # ejemplos del contrato o los detectados por el motor, según exista data/hallazgos.json
    assert len(hallazgos) >= 6
    rangos = [ORDEN_SEVERIDAD[h["severidad"]] for h in hallazgos]
    assert rangos == sorted(rangos)


def test_descartar_sin_motivo_da_422(cliente):
    hid = cliente.get("/hallazgos").json()[0]["id"]
    assert cliente.post(f"/hallazgos/{hid}/descartar", json={}).status_code == 422
    assert cliente.post(f"/hallazgos/{hid}/descartar", json={"motivo": "   "}).status_code == 422


def test_aprobar_cambia_estado(cliente):
    hid = cliente.get("/hallazgos").json()[0]["id"]
    r = cliente.post(f"/hallazgos/{hid}/aprobar")
    assert r.status_code == 200
    assert r.json()["estado"] == "aprobado"


def test_hallazgo_inexistente_da_404(cliente):
    assert cliente.post("/hallazgos/H-999999/aprobar").status_code == 404


def test_aprobar_registra_evento(cliente):
    hid = cliente.get("/hallazgos").json()[-1]["id"]
    cliente.post(f"/hallazgos/{hid}/aprobar")
    ultimo = cliente.get("/eventos").json()[0]
    assert ultimo["tipo"] == "hallazgo_aprobado"
    assert ultimo["hallazgo_id"] == hid


def test_health_informa_modo_memoria(cliente):
    assert cliente.get("/health").json()["datos"] == "memoria"


def test_con_api_key_los_cambios_exigen_header(cliente, monkeypatch):
    import backend.app as modulo
    monkeypatch.setattr(modulo, "API_KEY", "secreta")
    hid = cliente.get("/hallazgos").json()[0]["id"]
    assert cliente.post(f"/hallazgos/{hid}/aprobar").status_code == 401
    assert cliente.get("/eventos").status_code == 401
    r = cliente.post(f"/hallazgos/{hid}/aprobar", headers={"X-Api-Key": "secreta"})
    assert r.status_code == 200
