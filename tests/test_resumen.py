"""El resumen diario al coordinador (fase 8): texto determinista desde la
bitácora y envío por el canal, sin red (sin credenciales queda en respaldo)."""
import os
import re

os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_KEY"] = ""
os.environ["API_KEY"] = ""
for _v in ("WHATSAPP_TOKEN", "WHATSAPP_PHONE_NUMBER_ID", "WHATSAPP_APP_SECRET"):
    os.environ[_v] = ""

from fastapi.testclient import TestClient  # noqa: E402

import backend.app as api  # noqa: E402


def test_resumen_diario_cuenta_y_envia():
    c = TestClient(api.app)
    c.post("/hallazgos/H-001/aprobar")
    c.post("/hallazgos/H-002/descartar", json={"motivo": "Ducto fuera de servicio"})

    r = c.post("/whatsapp/resumen")
    assert r.status_code == 200
    d = r.json()
    assert "Resumen del día" in d["texto"]
    # El repo en memoria se comparte con otros tests: los conteos son "al menos"
    m = re.search(r"Decisiones: (\d+) aprobados, (\d+) descartados", d["texto"])
    assert m and int(m.group(1)) >= 1 and int(m.group(2)) >= 1
    # Sale al coordinador; sin credenciales queda en pantalla (respaldo)
    assert d["mensajes"] and d["mensajes"][0]["rol"] == "coordinador"
    assert d["mensajes"][0]["estado"] == "respaldo"
    # Queda en la bitácora
    eventos = c.get("/eventos").json()
    assert any(e["tipo"] == "resumen_enviado" for e in eventos)
