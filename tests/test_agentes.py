"""Agentes redactor y de alternativas: sin red, con un modelo falso."""
import json
import os
from types import SimpleNamespace as NS

# Igual que el resto: en memoria y sin llave, antes de importar la API.
os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_KEY"] = ""
os.environ["API_KEY"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from jsonschema import Draft202012Validator  # noqa: E402

from backend import app as api  # noqa: E402
from backend.agentes import alternativas, base, redactor  # noqa: E402

ESQUEMA = Draft202012Validator(json.loads(
    (api.RAIZ / "contrato" / "hallazgo.schema.json").read_text(encoding="utf-8")))

HALLAZGO = {"id": "H-012", "tipo": "viga_ducto", "severidad": "alta",
            "elementos": ["1LyXKJ$ujBbetSpJ2OYIQW", "2LH4FTlqn3j9FfQ6cOeOAD"],
            "especialidades": ["estructura", "clima"], "piso": "N3",
            "posicion": [1.0, 2.0, 3.0], "evidencia": {"penetracion_m": 0.08},
            "responsable": "clima", "estado": "propuesto"}


class Modelo:
    """Cliente falso: devuelve en orden los objetos (o textos) que se le dan."""

    def __init__(self, *salidas, stop="end_turn"):
        self.salidas, self.stop, self.pedidos = list(salidas), stop, []
        self.messages = NS(create=self._crear)

    def _crear(self, **kw):
        self.pedidos.append(kw)
        salida = self.salidas.pop(0)
        if isinstance(salida, Exception):
            raise salida
        texto = salida if isinstance(salida, str) else json.dumps(salida)
        return NS(stop_reason=self.stop, content=[NS(type="text", text=texto)])


@pytest.fixture(autouse=True)
def sin_llaves(monkeypatch):
    for var in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(var, raising=False)


BUENO = {"observacion": "La viga del eje 3 entre D y E del piso N3 cruza el ducto de clima en 8 cm.",
         "solicitud": "Se solicita a Clima desviar el ducto bajo la viga o proponer otra solución."}


# ------------------------------------------------------------------- redactor

def test_redacta_con_el_modelo_y_el_servidor_pone_rdi_y_referencias():
    modelo = Modelo(BUENO)
    textos, origen = redactor.redactar(HALLAZGO, modelo)
    assert origen == "agente" and textos["requiere_revision"] is False
    assert textos["observacion"] == BUENO["observacion"]
    assert textos["consulta"].startswith("RDI-012 (H-012): Se solicita a Clima")
    assert "1LyXKJ$ujBbetSpJ2OYIQW" in textos["consulta"]
    assert list(ESQUEMA.iter_errors({**HALLAZGO, **textos})) == []
    # Al modelo no le llegan GlobalIds ni el id del hallazgo; sí el nombre de obra
    pedido = modelo.pedidos[0]["messages"][0]["content"]
    assert "1LyXKJ" not in pedido and "H-012" not in pedido
    assert "viga del eje 3 entre D y E" in pedido
    assert modelo.pedidos[0]["output_config"]["format"]["type"] == "json_schema"


def test_reintenta_una_vez_si_la_salida_no_sirve():
    malo = {"observacion": "RDI-999: choque en 2LH4FTlqn3j9FfQ6cOeOAD", "solicitud": "Revisar."}
    modelo = Modelo(malo, BUENO)
    textos, origen = redactor.redactar(HALLAZGO, modelo)
    assert origen == "agente" and len(modelo.pedidos) == 2
    assert "se rechazó" in modelo.pedidos[1]["messages"][0]["content"]
    assert textos["observacion"] == BUENO["observacion"]


@pytest.mark.parametrize("modelo", [
    Modelo("no soy json", "tampoco"),
    Modelo(RuntimeError("sin red")),
    Modelo(BUENO, BUENO, stop="refusal"),
])
def test_si_el_modelo_falla_queda_la_plantilla_y_requiere_revision(modelo):
    textos, origen = redactor.redactar(HALLAZGO, modelo)
    assert origen == "plantilla" and textos["requiere_revision"] is True
    assert "8 cm" in textos["observacion"] and textos["consulta"].startswith("RDI-012 (H-012): ")
    assert list(ESQUEMA.iter_errors({**HALLAZGO, **textos})) == []


@pytest.mark.parametrize("tipo, evidencia, esperado", [
    ("viga_ducto", {"penetracion_m": 0.315}, "31,5 cm"),
    ("losa_sin_pasada", {"penetracion_m": 0.32}, "32 cm"),
    ("holgura_mantencion", {"distancia_m": 0.029, "minimo_m": 0.1}, "2,9 cm"),
    ("muro_sobre_pilar", {"penetracion_m": 0.158}, "15,8 cm"),
    ("vano_distinto", {"ancho_arquitectura_m": 1.86, "ancho_estructura_m": 1.4,
                       "convencion_proyecto_m": 0.21}, "1,86 m"),
    ("cielo_bajo_altura", {"altura_libre_m": 2.2, "minimo_m": 2.35}, "2,20 m"),
])
def test_sin_llave_la_plantilla_cubre_los_seis_tipos(tipo, evidencia, esperado):
    textos, origen = redactor.redactar({**HALLAZGO, "tipo": tipo, "evidencia": evidencia})
    assert origen == "plantilla" and textos["requiere_revision"] is False
    assert esperado in textos["observacion"]


# --------------------------------------------------------------- alternativas

def test_el_catalogo_lo_decide_el_codigo_no_el_modelo():
    assert alternativas.aplicables("viga_ducto") == ["desviar_ducto", "subir_ducto", "pasada_con_refuerzo"]
    assert alternativas.aplicables("vano_distinto") == []
    assert alternativas.proponer({**HALLAZGO, "tipo": "muro_sobre_pilar"}) == ([], "catalogo")


def test_el_modelo_ordena_y_justifica_dentro_del_catalogo():
    orden = {"alternativas": [
        {"accion": "subir_ducto", "justificacion": "Hay espacio sobre la viga."},
        {"accion": "desviar_ducto", "justificacion": "Pasa bajo la viga y lo tapa el cielo."},
        {"accion": "pasada_con_refuerzo", "justificacion": "Solo si el calculista lo autoriza."}]}
    modelo = Modelo(orden)
    alts, origen = alternativas.proponer(HALLAZGO, modelo)
    assert origen == "agente" and [a["id"] for a in alts] == ["A1", "A2", "A3"]
    assert [a["accion"] for a in alts] == ["subir_ducto", "desviar_ducto", "pasada_con_refuerzo"]
    assert alts[2]["requiere"] == "calculista" and alts[0]["requiere"] == "coordinador"
    assert list(ESQUEMA.iter_errors({**HALLAZGO, "alternativas": alts})) == []
    # El esquema que ve el modelo solo admite las acciones aplicables
    enum = modelo.pedidos[0]["output_config"]["format"]["schema"]["properties"][
        "alternativas"]["items"]["properties"]["accion"]["enum"]
    assert "bajar_cielo" not in enum


def test_una_accion_fuera_del_catalogo_o_faltante_se_rechaza():
    fuera = {"alternativas": [{"accion": "demoler_viga", "justificacion": "x"}]}
    incompleto = {"alternativas": [{"accion": "subir_ducto", "justificacion": "x"}]}
    alts, origen = alternativas.proponer(HALLAZGO, Modelo(fuera, incompleto))
    assert origen == "catalogo"  # dos fallos: orden por defecto del catálogo
    assert [a["accion"] for a in alts] == alternativas.aplicables("viga_ducto")


# ------------------------------------------------------------------------ API

@pytest.fixture()
def cliente():
    return TestClient(api.app)


def _un_hallazgo(cliente, tipo="viga_ducto"):
    return next(h for h in cliente.get("/hallazgos").json()
                if h["tipo"] == tipo and not h.get("consulta"))


def test_ruta_redactar_guarda_registra_y_es_idempotente(cliente, monkeypatch):
    h = _un_hallazgo(cliente)
    r = cliente.post(f"/hallazgos/{h['id']}/redactar").json()
    assert r["consulta"].startswith(redactor.numero_rdi(h["id"])) and r["observacion"]
    assert r["estado"] == h["estado"]  # redactar no aprueba ni envía nada
    evento = cliente.get("/eventos").json()[0]
    assert (evento["tipo"], evento["actor"], evento["hallazgo_id"]) == ("hallazgo_redactado", "agente", h["id"])

    monkeypatch.setattr(redactor, "redactar", lambda *a, **k: pytest.fail("no debe volver a redactar"))
    assert cliente.post(f"/hallazgos/{h['id']}/redactar").json()["consulta"] == r["consulta"]
    assert cliente.post("/hallazgos/H-99999/redactar").status_code == 404


def test_ruta_redactar_lote_esta_acotada(cliente):
    r = cliente.post("/hallazgos/redactar", json={"limite": 3}).json()["redactados"]
    assert len(r) == 3 and all(h["consulta"] for h in r)
    assert cliente.post("/hallazgos/redactar", json={"limite": 500}).status_code == 422


def test_ruta_alternativas_sin_ifc_propone_y_deja_lo_verificable_pendiente(cliente, monkeypatch, tmp_path):
    monkeypatch.setattr(api, "DATOS", tmp_path)  # un despliegue sin modelos, como Vercel
    h = _un_hallazgo(cliente)
    r = cliente.post(f"/hallazgos/{h['id']}/alternativas").json()
    por_accion = {a["accion"]: a for a in r["alternativas"]}
    assert set(por_accion) == {"desviar_ducto", "subir_ducto", "pasada_con_refuerzo"}
    assert por_accion["pasada_con_refuerzo"]["requiere"] == "calculista"
    assert por_accion["pasada_con_refuerzo"]["costo_clp"] == 350000  # precio de lista (datos de ejemplo)
    assert por_accion["desviar_ducto"]["choques_nuevos"] is None  # la geometría corre donde están los IFC
    assert list(ESQUEMA.iter_errors(r)) == []
    assert cliente.get("/eventos").json()[0]["tipo"] == "alternativas_propuestas"


def test_base_sin_llave_no_llama_a_nadie():
    assert base.pedir_json("s", "u", {"type": "object"}) is None
