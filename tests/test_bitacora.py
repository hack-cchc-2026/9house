"""Bitácora de cambios: se arma de los cambios y eventos guardados."""
import os

os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_KEY"] = ""
os.environ["API_KEY"] = ""

from backend import bitacora  # noqa: E402

CAMBIO = {"id": "C-001", "texto": "Bajamos la viga a 70 cm", "autor": "estructura",
          "origen": "whatsapp_audio", "creado_en": "2026-12-19T18:00:00+00:00",
          "elementos": ["g1"], "propiedad": "altura_m", "valor": 0.7,
          "hallazgos_generados": ["H-1130", "H-1128"]}


def evento(tipo, actor, en, hallazgo_id=None, cambio_id=None, **detalle):
    return {"tipo": tipo, "actor": actor, "hallazgo_id": hallazgo_id, "cambio_id": cambio_id,
            "detalle": detalle, "creado_en": f"2026-12-19T18:{en:02d}:00+00:00"}


def test_junta_quien_pidio_aviso_acuse_y_aprobacion():
    eventos = [
        evento("hallazgo_aprobado", "coordinador", 9, hallazgo_id="H-1128"),
        evento("acuse_recibido", "clima", 5, cambio_id="C-001"),
        evento("aviso_enviado", "agente", 1, cambio_id="C-001", afectados=["clima"], entregados=1),
        evento("hallazgo_descartado", "coordinador", 10, hallazgo_id="H-1130", motivo="ya resuelto"),
        evento("hallazgo_aprobado", "coordinador", 11, hallazgo_id="H-0001"),  # de otro cambio
        evento("acuse_recibido", "clima", 12, cambio_id="C-002"),
    ]
    (r,) = bitacora.armar([CAMBIO], eventos)
    assert r["pidio"] == "estructura" and r["origen"] == "whatsapp_audio"
    assert r["hallazgos"] == ["H-1128", "H-1130"]
    assert r["afectados"] == ["clima"] and r["avisos_entregados"] == 1
    assert [a["actor"] for a in r["acuses"]] == ["clima"]
    assert [a["hallazgo"] for a in r["aprobados"]] == ["H-1128"]
    assert r["descartados"][0]["motivo"] == "ya resuelto"


def test_sin_eventos_el_cambio_igual_queda_registrado():
    (r,) = bitacora.armar([CAMBIO], [])
    assert r["afectados"] == [] and r["acuses"] == [] and r["aprobados"] == []


def test_ruta_bitacora_lista_los_cambios_guardados():
    from fastapi.testclient import TestClient

    from backend.app import app, repo

    repo.guardar_cambio({k: v for k, v in CAMBIO.items() if k != "creado_en"})
    repo.registrar_evento("aviso_enviado", "agente", cambio_id="C-001",
                          detalle={"afectados": ["clima"], "entregados": 0})
    r = TestClient(app).get("/bitacora")
    assert r.status_code == 200, r.text
    registro = next(x for x in r.json() if x["id"] == "C-001")
    assert registro["afectados"] == ["clima"] and registro["en"]
