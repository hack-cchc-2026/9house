"""El canal de WhatsApp de punta a punta, sin red: Twilio, la transcripción,
el modelo y el motor de geometría se reemplazan por dobles. Lo que se prueba
es lo nuestro: qué pasa con cada mensaje que entra y qué sale a quién."""
import os
import sys
import types
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient

os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_KEY"] = ""
os.environ["API_KEY"] = ""

import backend.app as api  # noqa: E402
from backend.agentes import elementos, interprete  # noqa: E402
from backend.canales import transcripcion, whatsapp  # noqa: E402

CALCULISTA = "whatsapp:+56911111111"
CLIMA = "whatsapp:+56922222222"
VIGA, DUCTO = "GID_VIGA_PRUEBA", "GID_DUCTO_PRUEBA"


class ModeloFalso:
    """Cliente de Anthropic de mentira: devuelve las respuestas del guion en orden."""

    def __init__(self, *guion):
        self.guion = list(guion)
        self.llamadas = []
        self.messages = self

    def create(self, **kwargs):
        self.llamadas.append(kwargs)
        return self.guion.pop(0)


def usa(nombre, entrada, uid="tu_1"):
    return NS(stop_reason="tool_use",
              content=[NS(type="tool_use", id=uid, name=nombre, input=entrada)])


def dice(texto):
    return NS(stop_reason="end_turn", content=[NS(type="text", text=texto)])


@pytest.fixture()
def cliente(monkeypatch):
    """API en memoria, sin Twilio ni llaves, y sin restos de otra prueba."""
    for var in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WHATSAPP_FROM",
                "TWILIO_SANDBOX_CODE", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN",
                "TRANSCRIPCION_API_KEY", "API_BASE_URL", "WHATSAPP_WEBHOOK_URL"):
        monkeypatch.delenv(var, raising=False)
    api.repo.borrar_datos_personales()
    monkeypatch.setattr(api.canal, "_cliente_agente", None)
    return TestClient(api.app)


@pytest.fixture()
def twilio(monkeypatch):
    """Twilio configurado, con el envío capturado en una lista."""
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "ACprueba")
    monkeypatch.setenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
    salidas = []

    def enviar(telefono, texto, media_url=None):
        salidas.append({"telefono": telefono, "texto": texto, "media_url": media_url})
        return f"SM{len(salidas):04d}"

    monkeypatch.setattr(whatsapp, "enviar", enviar)
    monkeypatch.setattr(whatsapp, "configurado", lambda: True)
    return salidas


@pytest.fixture()
def motor(monkeypatch):
    """El motor de geometría de mentira: todo cambio choca con un ducto."""
    def aplicar(cambio):
        return [{"tipo": "viga_ducto", "severidad": "alta",
                 "elementos": [cambio["elementos"][0], DUCTO],
                 "especialidades": ["estructura", "clima"], "piso": "N3",
                 "posicion": [1.0, 2.0, 3.0], "evidencia": {"penetracion_m": 0.12},
                 "responsable": "clima", "estado": "propuesto",
                 "origen_cambio": cambio["id"]}], "/tmp/copia.ifc"

    falso = types.ModuleType("backend.motor.cambios")
    falso.aplicar = aplicar
    import backend.motor
    monkeypatch.setitem(sys.modules, "backend.motor.cambios", falso)
    monkeypatch.setattr(backend.motor, "cambios", falso, raising=False)
    monkeypatch.setattr(api, "exigir_ifc", lambda: None)


def entra(cliente, desde, texto="", sid=None, **extra):
    datos = {"From": desde, "Body": texto, **extra}
    if sid:
        datos["MessageSid"] = sid
    r = cliente.post("/webhooks/whatsapp", data=datos)
    assert r.status_code == 200, r.text
    return r


def propuesto(responsable=None):
    """Un hallazgo en 'propuesto' (otras pruebas comparten el repo en memoria
    y pueden haberlo aprobado: se devuelve a su estado inicial)."""
    h = next(h for h in api.repo.listar_hallazgos()
             if responsable is None or h.get("responsable") == responsable)
    api.repo.actualizar_hallazgo(h["id"], {"estado": "propuesto"})
    return h["id"]


def salientes(cliente):
    return [m for m in cliente.get("/mensajes").json() if m["direccion"] == "saliente"]


# ------------------------------------------------------------------ transporte

def test_firma_de_twilio_con_el_ejemplo_de_su_documentacion():
    url = "https://mycompany.com/myapp.php?foo=1&bar=2"
    parametros = {"CallSid": "CA1234567890ABCDE", "Caller": "+12349013030", "Digits": "1234",
                  "From": "+12349013030", "To": "+18005551212"}
    assert whatsapp.firma_valida(url, parametros, "0/KCTR6DLpKmkAf8muzZqo1nDgQ=", "12345")
    assert not whatsapp.firma_valida(url, {**parametros, "Digits": "9999"},
                                     "0/KCTR6DLpKmkAf8muzZqo1nDgQ=", "12345")
    assert not whatsapp.firma_valida(url, parametros, "", "12345")


def test_normaliza_telefonos_y_reconoce_roles():
    assert whatsapp.normalizar("whatsapp:+56 9 1234-5678") == "+56912345678"
    assert whatsapp.ocultar("+56912345678") == "…5678"
    assert whatsapp.rol_declarado("Soy calculista") == "estructura"
    assert whatsapp.rol_declarado("soy el arquitecto") == "arquitectura"
    assert whatsapp.rol_declarado("Soy clima") == "clima"
    assert whatsapp.rol_declarado("bajamos la viga") is None


def test_adjuntos_solo_desde_twilio():
    for url in ("https://evil.example/audio.ogg", "http://api.twilio.com/a",
                "https://api.twilio.com.evil.example/a"):
        with pytest.raises(ValueError):
            whatsapp.descargar_adjunto(url)


def test_enviar_arma_la_llamada_a_twilio(monkeypatch):
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "ACprueba")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "secreto")
    monkeypatch.setenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
    visto = {}

    def post(url, data, auth, timeout):
        visto.update(url=url, data=data, auth=auth)
        return NS(status_code=201, json=lambda: {"sid": "SM123"})

    monkeypatch.setattr(whatsapp.requests, "post", post)
    assert whatsapp.enviar("+56911111111", "x" * 2000, "https://img/h.png") == "SM123"
    assert visto["url"].endswith("/Accounts/ACprueba/Messages.json")
    assert visto["auth"] == ("ACprueba", "secreto")
    assert visto["data"]["From"] == "whatsapp:+14155238886"
    assert visto["data"]["To"] == "whatsapp:+56911111111"
    assert len(visto["data"]["Body"]) == 1600 and visto["data"]["MediaUrl"] == "https://img/h.png"

    monkeypatch.setattr(whatsapp.requests, "post", lambda *a, **k: NS(status_code=400))
    with pytest.raises(RuntimeError):
        whatsapp.enviar("+56911111111", "hola")


def test_enlaces_para_los_qr(cliente, monkeypatch):
    datos = cliente.get("/whatsapp/roles").json()
    assert datos["modo"] == "respaldo" and datos["unirse"] is None
    assert {r["rol"] for r in datos["roles"]} == {"arquitectura", "estructura", "clima"}

    monkeypatch.setenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
    monkeypatch.setenv("TWILIO_SANDBOX_CODE", "sunny-tiger")
    entra(cliente, CALCULISTA, "Soy calculista")
    datos = cliente.get("/whatsapp/roles").json()
    assert datos["unirse"] == "https://wa.me/14155238886?text=join%20sunny-tiger"
    calculista = next(r for r in datos["roles"] if r["rol"] == "estructura")
    assert calculista["enlace"] == "https://wa.me/14155238886?text=Soy%20calculista"
    assert calculista["registrados"] == 1


# --------------------------------------------------------------------- webhook

def test_webhook_exige_la_firma_cuando_hay_twilio(cliente, monkeypatch):
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "secreto")
    monkeypatch.setenv("API_BASE_URL", "https://api.ejemplo.cl/")
    datos = {"From": CALCULISTA, "Body": "Soy calculista"}
    assert cliente.post("/webhooks/whatsapp", data=datos).status_code == 403
    assert cliente.post("/webhooks/whatsapp", data=datos,
                        headers={"X-Twilio-Signature": "mala"}).status_code == 403
    assert cliente.get("/mensajes").json() == []

    import base64
    import hashlib
    import hmac
    base = "https://api.ejemplo.cl/webhooks/whatsapp" + "".join(k + datos[k] for k in sorted(datos))
    firma = base64.b64encode(hmac.new(b"secreto", base.encode(), hashlib.sha1).digest()).decode()
    r = cliente.post("/webhooks/whatsapp", data=datos, headers={"X-Twilio-Signature": firma})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/xml")
    assert len(cliente.get("/mensajes").json()) == 2  # el entrante y la bienvenida


def test_webhook_sin_twilio_usa_la_llave_de_la_api(cliente, monkeypatch):
    monkeypatch.setattr(api, "API_KEY", "secreta")
    datos = {"From": CALCULISTA, "Body": "hola"}
    assert cliente.post("/webhooks/whatsapp", data=datos).status_code == 401
    assert cliente.post("/webhooks/whatsapp", data=datos,
                        headers={"X-Api-Key": "secreta"}).status_code == 200
    assert cliente.post("/webhooks/whatsapp", data={"Body": "sin remitente"},
                        headers={"X-Api-Key": "secreta"}).status_code == 422


def test_desconocido_recibe_la_pregunta_por_su_rol(cliente):
    entra(cliente, CALCULISTA, "join sunny-tiger")
    (bienvenida,) = salientes(cliente)
    assert "Soy calculista" in bienvenida["texto"]
    assert api.repo.listar_especialistas() == []


def test_registro_por_rol_y_cambio_de_rol(cliente):
    entra(cliente, CALCULISTA, "Soy calculista", ProfileName="Ana")
    (esp,) = api.repo.listar_especialistas()
    assert (esp["rol"], esp["telefono"], esp["nombre"]) == ("estructura", "+56911111111", "Ana")
    assert "calculista" in salientes(cliente)[0]["texto"]
    assert cliente.get("/eventos").json()[0]["tipo"] == "especialista_registrado"

    entra(cliente, CALCULISTA, "Soy clima")  # escaneó otro QR
    (esp,) = api.repo.listar_especialistas()
    assert esp["rol"] == "clima"


def test_reintento_de_twilio_no_se_procesa_dos_veces(cliente):
    entra(cliente, CALCULISTA, "Soy calculista", sid="SM-uno")
    entra(cliente, CALCULISTA, "Soy calculista", sid="SM-uno")
    assert len(cliente.get("/mensajes").json()) == 2


def test_mensajes_en_pantalla_no_muestran_el_telefono(cliente):
    entra(cliente, CALCULISTA, "Soy calculista")
    for m in cliente.get("/mensajes").json():
        assert m["telefono"] == "…1111"
        assert m["estado"] in ("recibido", "respaldo")


def test_foto_queda_como_evidencia_sin_interpretarse(cliente):
    entra(cliente, CALCULISTA, "Soy calculista")
    foto = "https://api.twilio.com/2010-04-01/Accounts/AC/Messages/MM/Media/ME1"
    entra(cliente, CALCULISTA, "", NumMedia="1", MediaUrl0=foto, MediaContentType0="image/jpeg")
    assert "evidencia" in salientes(cliente)[0]["texto"]
    evento = next(e for e in cliente.get("/eventos").json() if e["tipo"] == "foto_recibida")
    assert evento["adjunto"] == foto and evento["actor"] == "estructura"


def test_sin_llave_del_modelo_el_mensaje_igual_queda_en_la_bitacora(cliente):
    entra(cliente, CALCULISTA, "Soy calculista")
    entra(cliente, CALCULISTA, "Bajamos la viga del eje C a 70 cm")
    assert salientes(cliente)[0]["texto"] == interprete.SIN_AGENTE
    recibido = next(e for e in cliente.get("/eventos").json() if e["tipo"] == "mensaje_recibido")
    assert recibido["detalle"]["texto"] == "Bajamos la viga del eje C a 70 cm"


def test_si_el_modelo_falla_el_especialista_recibe_respuesta(cliente, monkeypatch):
    entra(cliente, CALCULISTA, "Soy calculista")

    class Roto:
        messages = property(lambda self: self)

        def create(self, **_):
            raise ConnectionError("sin red")

    monkeypatch.setattr(api.canal, "_cliente_agente", Roto())
    entra(cliente, CALCULISTA, "Bajamos la viga")
    assert salientes(cliente)[0]["texto"] == interprete.SIN_AGENTE
    assert any(e["tipo"] == "agente_fallo" for e in cliente.get("/eventos").json())


# ------------------------------------------------- el flujo de la demo (fase 5)

def test_audio_de_la_viga_genera_aviso_solo_a_clima(cliente, twilio, motor, monkeypatch):
    entra(cliente, CALCULISTA, "Soy calculista")
    entra(cliente, CLIMA, "Soy clima")
    entra(cliente, "whatsapp:+56933333333", "Soy arquitecto")
    twilio.clear()

    dicho = "Bajamos la viga del eje C del tercer piso a 70 centímetros"
    audio = "https://api.twilio.com/2010-04-01/Accounts/AC/Messages/MM/Media/ME9"
    monkeypatch.setenv("TRANSCRIPCION_API_KEY", "k")
    monkeypatch.setattr(whatsapp, "descargar_adjunto", lambda url: (b"OggS", "audio/ogg"))
    monkeypatch.setattr(transcripcion, "transcribir", lambda datos, mime: dicho)
    modelo = ModeloFalso(
        usa("buscar_elementos", {"clase": "viga", "piso": "N3"}),
        usa("registrar_cambio", {"elemento": VIGA, "propiedad": "altura_m", "valor": 0.7}),
        dice("Registrado C-001: genera 1 conflicto con clima, ya le avisé."))
    monkeypatch.setattr(api.canal, "_cliente_agente", modelo)
    antes = len(cliente.get("/hallazgos").json())

    entra(cliente, CALCULISTA, "", sid="SM-audio", NumMedia="1", MediaUrl0=audio,
          MediaContentType0="audio/ogg; codecs=opus")

    # El agente recibió la transcripción y el resultado real del motor
    assert modelo.llamadas[0]["messages"][-1] == {"role": "user", "content": dicho}
    assert "estructura" in modelo.llamadas[0]["system"]
    resultado = modelo.llamadas[2]["messages"][-1]["content"][0]
    assert resultado["is_error"] is False and '"conflictos_nuevos": 1' in resultado["content"]

    # El cambio quedó en el contrato, con autor y origen puestos por el servidor
    nuevos = [h for h in cliente.get("/hallazgos").json() if h.get("origen_cambio")]
    assert len(cliente.get("/hallazgos").json()) == antes + 1
    cambio_id = nuevos[-1]["origen_cambio"]
    guardado = api.repo._cambios[cambio_id]
    assert (guardado["origen"], guardado["autor"], guardado["texto"]) == ("whatsapp_audio", "estructura", dicho)
    assert (guardado["elementos"], guardado["propiedad"], guardado["valor"]) == ([VIGA], "altura_m", 0.7)

    # Aviso solo al afectado (clima) y respuesta al autor; arquitectura no recibe nada
    assert [s["telefono"] for s in twilio] == ["+56922222222", "+56911111111"]
    assert cambio_id in twilio[0]["texto"] and "12 cm" in twilio[0]["texto"]
    assert twilio[1]["texto"].startswith("Registrado")

    tipos = [e["tipo"] for e in cliente.get("/eventos").json()]
    for esperado in ("mensaje_recibido", "audio_transcrito", "cambio_aplicado", "aviso_enviado"):
        assert esperado in tipos

    # Clima acusa recibo
    entra(cliente, CLIMA, "Recibido")
    aviso = next(m for m in cliente.get("/mensajes").json() if m["tipo"] == "aviso_cambio")
    assert aviso["acusado_en"] and cambio_id in twilio[-1]["texto"]
    acuse = next(e for e in cliente.get("/eventos").json() if e["tipo"] == "acuse_recibido")
    assert (acuse["actor"], acuse["cambio_id"]) == ("clima", cambio_id)


def test_audio_sin_transcripcion_pide_texto(cliente):
    entra(cliente, CALCULISTA, "Soy calculista")
    entra(cliente, CALCULISTA, "", NumMedia="1", MediaContentType0="audio/ogg",
          MediaUrl0="https://api.twilio.com/2010-04-01/Accounts/AC/Messages/MM/Media/ME9")
    assert "no pude transcribirlo" in salientes(cliente)[0]["texto"]


def test_cambio_por_la_web_tambien_avisa_al_afectado(cliente, motor):
    entra(cliente, CLIMA, "Soy clima")
    r = cliente.post("/cambios", json={"origen": "web", "autor": "estructura", "texto": "Viga a 0,7 m",
                                       "elementos": [VIGA], "propiedad": "altura_m", "valor": 0.7})
    assert r.status_code == 200 and r.json()["afectados"] == ["clima"]
    aviso = salientes(cliente)[0]
    assert (aviso["tipo"], aviso["rol"], aviso["estado"]) == ("aviso_cambio", "clima", "respaldo")


def test_si_el_motor_no_puede_el_cambio_queda_pendiente(cliente, monkeypatch):
    """Sin IFC en este despliegue: el agente lo sabe y el cambio no se pierde."""
    monkeypatch.setattr(api, "exigir_ifc", lambda: (_ for _ in ()).throw(
        api.HTTPException(503, "Este despliegue no tiene los IFC")))
    entra(cliente, CALCULISTA, "Soy calculista")
    modelo = ModeloFalso(
        usa("registrar_cambio", {"elemento": VIGA, "propiedad": "altura_m", "valor": 0.7}),
        dice("No pude aplicarlo, quedó anotado."))
    monkeypatch.setattr(api.canal, "_cliente_agente", modelo)
    entra(cliente, CALCULISTA, "Bajamos la viga a 70 cm")

    resultado = modelo.llamadas[1]["messages"][-1]["content"][0]
    assert resultado["is_error"] is True and "IFC" in resultado["content"]
    pendiente = next(e for e in cliente.get("/eventos").json() if e["tipo"] == "cambio_pendiente")
    assert pendiente["detalle"]["cambio"]["elementos"] == [VIGA]


def test_la_conversacion_anterior_llega_al_agente(cliente, monkeypatch):
    entra(cliente, CALCULISTA, "Soy calculista")
    modelo = ModeloFalso(dice("¿Cuál viga del piso 3?"), dice("Anotado."))
    monkeypatch.setattr(api.canal, "_cliente_agente", modelo)
    entra(cliente, CALCULISTA, "Bajamos una viga del piso 3")
    entra(cliente, CALCULISTA, "La del H-001")
    historia = modelo.llamadas[1]["messages"]
    assert historia[0]["role"] == "user"
    assert [m["content"] for m in historia[-3:]] == [
        "Bajamos una viga del piso 3", "¿Cuál viga del piso 3?", "La del H-001"]


# ------------------------------------------------- consulta al aprobar (fase 4)

def test_aprobar_envia_la_consulta_y_el_especialista_responde(cliente, twilio, monkeypatch):
    hid = propuesto("clima")
    entra(cliente, CLIMA, "Soy clima")
    twilio.clear()

    assert cliente.post(f"/hallazgos/{hid}/aprobar").json()["estado"] == "enviado"
    assert twilio[0]["telefono"] == "+56922222222" and hid in twilio[0]["texto"]
    assert cliente.get("/eventos").json()[0]["tipo"] == "hallazgo_enviado"

    # Clima contesta la consulta por WhatsApp
    modelo = ModeloFalso(
        usa("responder_consulta", {"hallazgo_id": hid, "respuesta": "Subo el ducto 25 cm"}),
        dice("Gracias, quedó registrada tu respuesta."))
    monkeypatch.setattr(api.canal, "_cliente_agente", modelo)
    entra(cliente, CLIMA, f"Para el {hid}: subo el ducto 25 cm")
    respondido = next(h for h in cliente.get("/hallazgos").json() if h["id"] == hid)
    assert (respondido["estado"], respondido["respuesta"]) == ("respondido", "Subo el ducto 25 cm")

    # Otra especialidad no puede responder por clima
    entra(cliente, CALCULISTA, "Soy calculista")
    otro = ModeloFalso(usa("responder_consulta", {"hallazgo_id": hid, "respuesta": "x"}), dice("No."))
    monkeypatch.setattr(api.canal, "_cliente_agente", otro)
    entra(cliente, CALCULISTA, f"Respondo el {hid}")
    assert otro.llamadas[1]["messages"][-1]["content"][0]["is_error"] is True


def test_aprobar_sin_whatsapp_queda_aprobado_y_se_ve_en_pantalla(cliente):
    hid = propuesto()
    assert cliente.post(f"/hallazgos/{hid}/aprobar").json()["estado"] == "aprobado"
    consulta = salientes(cliente)[0]
    assert (consulta["tipo"], consulta["hallazgo_id"], consulta["estado"]) == ("consulta", hid, "respaldo")
    assert consulta["telefono"] is None  # nadie registrado en ese rol


def test_enviar_exige_que_el_coordinador_haya_aprobado(cliente):
    assert cliente.post(f"/hallazgos/{propuesto()}/enviar").status_code == 409
    assert cliente.post("/hallazgos/H-999999/enviar").status_code == 404


def test_si_twilio_falla_el_mensaje_queda_fallido_y_nada_se_cae(cliente, twilio, monkeypatch):
    entra(cliente, CLIMA, "Soy clima")

    def falla(*_a, **_k):
        raise RuntimeError("Twilio rechazó el mensaje (HTTP 400)")

    monkeypatch.setattr(whatsapp, "enviar", falla)
    assert cliente.post(f"/hallazgos/{propuesto('clima')}/aprobar").json()["estado"] == "aprobado"
    assert salientes(cliente)[0]["estado"] == "fallido"


# ------------------------------------------- recordatorios, respaldo y limpieza

def test_recordatorio_una_sola_vez_a_quien_no_acusa(cliente, motor):
    entra(cliente, CLIMA, "Soy clima")
    cliente.post("/cambios", json={"origen": "web", "autor": "estructura", "texto": "Viga a 0,7 m",
                                   "elementos": [VIGA], "propiedad": "altura_m", "valor": 0.7})
    assert cliente.post("/whatsapp/recordatorios?minutos=30").json()["enviados"] == []

    aviso = next(m for m in api.repo.listar_mensajes() if m["tipo"] == "aviso_cambio")
    hace_una_hora = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    api.repo.actualizar_mensaje(aviso["id"], {"creado_en": hace_una_hora})

    (recordatorio,) = cliente.post("/whatsapp/recordatorios?minutos=30").json()["enviados"]
    assert recordatorio["tipo"] == "recordatorio" and aviso["cambio_id"] in recordatorio["texto"]
    assert cliente.post("/whatsapp/recordatorios?minutos=30").json()["enviados"] == []


def test_simular_conversa_sin_telefono(cliente, monkeypatch):
    modelo = ModeloFalso(usa("ver_pendientes", {}), dice("Tienes hallazgos abiertos."))
    monkeypatch.setattr(api.canal, "_cliente_agente", modelo)
    r = cliente.post("/whatsapp/simular", json={"rol": "clima", "texto": "¿Qué tengo pendiente?"})
    assert r.status_code == 200
    (respuesta,) = r.json()["respuestas"]
    assert respuesta["texto"] == "Tienes hallazgos abiertos." and respuesta["estado"] == "respaldo"
    assert '"total"' in modelo.llamadas[1]["messages"][-1]["content"][0]["content"]
    assert cliente.post("/whatsapp/simular", json={"rol": "jurado", "texto": "x"}).status_code == 422


def test_borrar_elimina_telefonos_y_mensajes(cliente):
    entra(cliente, CALCULISTA, "Soy calculista")
    entra(cliente, CLIMA, "Soy clima")
    assert cliente.delete("/especialistas").json() == {"borrados": 2}
    assert cliente.get("/mensajes").json() == []
    assert api.repo.listar_especialistas() == []
    # La bitácora tampoco se queda con el teléfono
    assert "5691" not in str(cliente.get("/eventos?limite=200").json())


def test_rutas_de_whatsapp_exigen_la_llave(cliente, monkeypatch):
    monkeypatch.setattr(api, "API_KEY", "secreta")
    assert cliente.get("/mensajes").status_code == 401
    assert cliente.post("/whatsapp/simular", json={"rol": "clima", "texto": "x"}).status_code == 401
    assert cliente.post("/whatsapp/recordatorios").status_code == 401
    assert cliente.delete("/especialistas").status_code == 401
    assert cliente.get("/whatsapp/roles").status_code == 200  # los QR son públicos


def test_health_informa_el_modo_del_canal(cliente):
    assert cliente.get("/health").json()["whatsapp"] == "respaldo"


# ------------------------------------------------------------ piezas del agente

def test_agente_sin_herramientas_responde_directo():
    modelo = ModeloFalso(dice("Hola."))
    assert interprete.responder("hola", "clima", [{"role": "assistant", "content": "antes"}],
                                {}, cliente=modelo) == "Hola."
    assert modelo.llamadas[0]["messages"] == [{"role": "user", "content": "hola"}]
    assert {t["name"] for t in modelo.llamadas[0]["tools"]} == {
        "buscar_elementos", "registrar_cambio", "ver_pendientes", "responder_consulta"}


def test_agente_corta_si_no_cierra():
    modelo = ModeloFalso(*[usa("ver_pendientes", {}, f"tu_{i}") for i in range(interprete.MAX_VUELTAS)])
    assert interprete.responder("x", "clima", [], {"ver_pendientes": lambda _: {}},
                                cliente=modelo) == interprete.SIN_AGENTE
    assert modelo.guion == []


def test_buscar_elementos_filtra_y_ordena_por_hallazgos(monkeypatch):
    indice = {"V1": {"especialidad": "estructura", "clase": "IfcBeam", "piso": "N3"},
              "V2": {"especialidad": "estructura", "clase": "IfcBeam", "piso": "N3"},
              "V3": {"especialidad": "estructura", "clase": "IfcBeam", "piso": "N4"},
              "D1": {"especialidad": "clima", "clase": "IfcDuctSegment", "piso": "N3"}}
    monkeypatch.setattr(elementos, "_indice", lambda: indice)
    monkeypatch.setattr(elementos, "_alias", lambda: {"eje c piso 3": "V2"})
    hallazgos = [{"id": "H-001", "elementos": ["V2", "D1"], "piso": "N3", "estado": "propuesto"},
                 {"id": "H-002", "elementos": ["V1", "D1"], "piso": "N3", "estado": "descartado"}]

    r = elementos.buscar(hallazgos, clase="viga", piso="n3")
    assert r["total"] == 2
    assert [c["gid"] for c in r["candidatos"]] == ["V2", "V1"]
    assert r["candidatos"][0]["hallazgos"] == ["H-001"] and r["candidatos"][1]["n_hallazgos"] == 0

    assert elementos.buscar(hallazgos, alias="la del Eje C, piso 3")["candidatos"][0]["gid"] == "V2"
    assert "nota" in elementos.buscar(hallazgos, clase="viga", alias="eje Z")
    assert [c["gid"] for c in elementos.buscar(hallazgos, hallazgo_id="h-001")["candidatos"]] == ["V2", "D1"]
    assert elementos.buscar(hallazgos, hallazgo_id="H-404")["total"] == 0


def test_transcribir_habla_el_formato_de_transcriptions(monkeypatch):
    assert transcripcion.transcribir(b"x", "audio/ogg") is None  # sin llave
    monkeypatch.setenv("TRANSCRIPCION_API_KEY", "k")
    visto = {}

    def post(url, headers, files, data, timeout):
        visto.update(url=url, headers=headers, archivo=files["file"], data=data)
        return NS(raise_for_status=lambda: None, json=lambda: {"text": " Bajamos la viga. "})

    monkeypatch.setattr(transcripcion.requests, "post", post)
    assert transcripcion.transcribir(b"OggS", "audio/ogg; codecs=opus") == "Bajamos la viga."
    assert visto["headers"] == {"Authorization": "Bearer k"}
    assert visto["archivo"][0] == "audio.ogg" and visto["archivo"][2] == "audio/ogg"
    assert visto["data"]["language"] == "es"
