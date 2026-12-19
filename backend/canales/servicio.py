"""El canal de WhatsApp: qué se hace con cada mensaje que entra y qué sale.

Entra: registro por rol (el QR), acuse "recibido", foto como evidencia,
audio (se transcribe) y texto; lo que no es un trámite va al agente.
Sale: aviso de cambio solo a los afectados, consulta al aprobar un hallazgo
y recordatorio a quien no acusa recibo.

Todo mensaje, entrante o saliente, queda guardado antes de hacer nada más:
es la bitácora y el modo de respaldo (los mensajes en pantalla) a la vez.
"""
from __future__ import annotations

import logging
import os
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Callable

from backend.agentes import elementos, interprete
from backend.canales import transcripcion, whatsapp
from backend.db import Repo

log = logging.getLogger("compatibiliza.canal")

SIMULADO = "simulado:"  # teléfonos del modo de respaldo: nunca salen a WhatsApp
ABIERTOS = ("propuesto", "aprobado", "enviado")
TURNOS_HISTORIAL = 8
VENTANA_RELATO = timedelta(minutes=5)  # mensajes del mismo especialista que cuentan un cambio
MAX_RELATO = 3
_ACUSE = re.compile(r"^\s*(recibido|recibida|ok|okey|okay|enterado|enterada|confirmo|"
                    r"confirmado|visto|listo|👍)\s*[.!]*\s*$", re.IGNORECASE)
_DICE_ROL = re.compile(r"^\s*(soy|rol)\b", re.IGNORECASE)
PEDIR_ROL = ("Hola, soy Compatibiliza. Para registrarte en el proyecto responde con tu rol: "
             "Soy arquitecto, Soy calculista o Soy clima.")


def coordinador_autorizado(telefono: str) -> bool:
    """El rol coordinador recibe el resumen del proyecto: no basta con decir
    "Soy coordinador", el teléfono tiene que estar en WHATSAPP_COORDINADORES
    (lista separada por comas). El modo simulado no sale a WhatsApp: pasa."""
    if telefono.startswith(SIMULADO):
        return True
    permitidos = {whatsapp.normalizar(t) for t in os.getenv("WHATSAPP_COORDINADORES", "").split(",")
                  if t.strip()}
    return telefono in permitidos


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def vista(mensaje: dict) -> dict:
    """El mensaje como se muestra en pantalla: sin el teléfono completo."""
    return {**mensaje, "telefono": whatsapp.ocultar(mensaje.get("telefono"))}


class Canal:
    def __init__(self, repo: Repo, aplicar_cambio: Callable[[dict], dict], cliente_agente=None):
        self._repo = repo
        self._aplicar_cambio = aplicar_cambio
        self._cliente_agente = cliente_agente  # solo pruebas

    @property
    def modo(self) -> str:
        return "meta" if whatsapp.configurado() else "respaldo"

    # ------------------------------------------------------------------ salida

    def _enviar(self, telefono: str | None, rol: str | None, tipo: str, texto: str, *,
                hallazgo_id: str | None = None, cambio_id: str | None = None,
                media_url: str | None = None, requiere_acuse: bool = False) -> dict:
        estado, sid = "respaldo", None
        if telefono and not telefono.startswith(SIMULADO) and whatsapp.configurado():
            try:
                sid = whatsapp.enviar(telefono, texto, media_url)
                estado = "enviado"
            except RuntimeError as e:
                log.warning("No salió el mensaje %s: %s", tipo, e)
                estado = "fallido"
        return self._repo.guardar_mensaje({
            "sid": sid, "direccion": "saliente", "telefono": telefono, "rol": rol,
            "tipo": tipo, "texto": texto, "media_url": media_url, "hallazgo_id": hallazgo_id,
            "cambio_id": cambio_id, "estado": estado, "requiere_acuse": requiere_acuse,
            "acusado_en": None, "recordado_en": None})

    def _enviar_a_rol(self, rol: str, tipo: str, texto: str, **extra) -> list[dict]:
        """A cada teléfono registrado en el rol. Si no hay ninguno, el mensaje
        queda igual guardado (sin teléfono) para verse en pantalla."""
        destinos = [e["telefono"] for e in self._repo.listar_especialistas(rol)] or [None]
        return [self._enviar(tel, rol, tipo, texto, **extra) for tel in destinos]

    def avisar_afectados(self, cambio: dict, hallazgos: list[dict]) -> list[dict]:
        """Un aviso por especialidad afectada, con sus conflictos. A nadie más."""
        enviados: list[dict] = []
        for rol in sorted({h["responsable"] for h in hallazgos}):
            propios = [h for h in hallazgos if h["responsable"] == rol]
            ids = ", ".join(h["id"] for h in propios[:5]) + ("…" if len(propios) > 5 else "")
            pisos = ", ".join(sorted({h["piso"] for h in propios}))
            mayor = max((h.get("evidencia", {}).get("penetracion_m", 0) for h in propios), default=0)
            n = len(propios)
            texto = (
                f"Cambio {cambio['id']} de {cambio['autor']}: «{cambio['texto']}».\n"
                f"Genera {n} conflicto{'s' if n != 1 else ''} con {rol} ({ids}) en piso {pisos}"
                + (f"; el mayor, {round(mayor * 100)} cm de cruce" if mayor else "") + ".\n"
                "Responde *recibido* para confirmar que lo viste.")
            enviados += self._enviar_a_rol(rol, "aviso_cambio", texto,
                                           cambio_id=cambio["id"], requiere_acuse=True)
        if enviados:
            self._repo.registrar_evento(
                "aviso_enviado", "agente", cambio_id=cambio["id"],
                detalle={"afectados": sorted({m["rol"] for m in enviados}),
                         "mensajes": len(enviados),
                         "entregados": sum(m["estado"] == "enviado" for m in enviados)})
        return enviados

    def enviar_consulta(self, hallazgo: dict) -> tuple[dict, list[dict]]:
        """La consulta de un hallazgo aprobado, a su responsable, con la imagen
        del choque si existe. Devuelve (hallazgo actualizado, mensajes)."""
        rol = hallazgo.get("responsable")
        if not rol:
            return hallazgo, []
        texto = hallazgo.get("consulta") or (
            f"Consulta {hallazgo['id']} · {hallazgo['tipo'].replace('_', ' ')} en piso "
            f"{hallazgo['piso']} (severidad {hallazgo['severidad']}).\n"
            + (hallazgo.get("observacion") or "Revisa el conflicto con tu especialidad.")
            + "\nResponde por aquí con tu solución.")
        captura = (hallazgo.get("evidencia") or {}).get("captura") or ""
        base = os.getenv("CAPTURAS_BASE_URL", "").rstrip("/")
        media = captura if captura.startswith("https://") else (f"{base}/{captura}" if base and captura else None)
        mensajes = self._enviar_a_rol(rol, "consulta", texto, hallazgo_id=hallazgo["id"],
                                      media_url=media, requiere_acuse=True)
        if any(m["estado"] == "enviado" for m in mensajes):
            hallazgo = self._repo.actualizar_hallazgo(hallazgo["id"], {"estado": "enviado"}) or hallazgo
            self._repo.registrar_evento("hallazgo_enviado", "agente", hallazgo["id"],
                                        {"responsable": rol, "mensajes": len(mensajes)})
        return hallazgo, mensajes

    def recordar(self, minutos: int = 30) -> list[dict]:
        """Un recordatorio (uno solo) a quien no acusó recibo en `minutos`."""
        limite = _ahora() - timedelta(minutes=minutos)
        enviados = []
        for m in self._repo.listar_mensajes(500):
            if (m["direccion"] != "saliente" or not m.get("requiere_acuse") or m.get("acusado_en")
                    or m.get("recordado_en") or not m.get("telefono")
                    or datetime.fromisoformat(m["creado_en"]) > limite):
                continue
            ref = m.get("cambio_id") or m.get("hallazgo_id") or ""
            enviados.append(self._enviar(
                m["telefono"], m["rol"], "recordatorio",
                f"Recordatorio: sigue pendiente tu confirmación de {ref}. Responde *recibido*.",
                hallazgo_id=m.get("hallazgo_id"), cambio_id=m.get("cambio_id")))
            self._repo.actualizar_mensaje(m["id"], {"recordado_en": _ahora().isoformat()})
            self._repo.registrar_evento("recordatorio_enviado", "agente", m.get("hallazgo_id"),
                                        {"rol": m["rol"]}, cambio_id=m.get("cambio_id"))
        return enviados

    def resumen_diario(self) -> tuple[str, list[dict]]:
        """El día en seis líneas, al coordinador por WhatsApp (fase 8)."""
        desde = _ahora() - timedelta(hours=24)
        hoy = []
        for e in self._repo.listar_eventos(200):
            cuando = e.get("creado_en")
            if isinstance(cuando, str):
                cuando = datetime.fromisoformat(cuando)
            if cuando and cuando >= desde:
                hoy.append(e)
        n = Counter(e["tipo"] for e in hoy)
        cambios = sorted({e["cambio_id"] for e in hoy
                          if e["tipo"] == "cambio_aplicado" and e.get("cambio_id")})
        nuevos = sum((e.get("detalle") or {}).get("hallazgos_nuevos", 0)
                     for e in hoy if e["tipo"] == "cambio_aplicado")
        estados = Counter(h["estado"] for h in self._repo.listar_hallazgos())
        texto = "\n".join([
            "Resumen del día · Compatibiliza",
            f"Cambios registrados: {n['cambio_aplicado']}"
            + (f" ({', '.join(cambios)})" if cambios else ""),
            f"Conflictos nuevos por cambios: {nuevos} · alternativas verificadas: {n['alternativa_verificada']}",
            f"Decisiones: {n['hallazgo_aprobado']} aprobados, {n['hallazgo_descartado']} descartados "
            f"· consultas enviadas: {n['hallazgo_enviado']}",
            f"Especialistas nuevos: {n['especialista_registrado']} · recordatorios: {n['recordatorio_enviado']}",
            f"Bandeja: {estados.get('propuesto', 0)} por revisar, "
            f"{estados.get('aprobado', 0) + estados.get('enviado', 0)} en curso, "
            f"{estados.get('respondido', 0) + estados.get('descartado', 0)} resueltos",
        ])
        mensajes = self._enviar_a_rol("coordinador", "resumen", texto)
        self._repo.registrar_evento("resumen_enviado", "agente",
                                    detalle={"mensajes": len(mensajes)})
        return texto, mensajes

    # ----------------------------------------------------------------- entrada

    def recibir(self, datos: dict) -> list[dict]:
        """Procesa un mensaje entrante (como lo entrega
        whatsapp.mensajes_del_webhook: id, de, nombre, tipo, texto, adjunto,
        mime) y devuelve los mensajes que salieron como respuesta."""
        sid = datos.get("id") or None
        if sid and self._repo.existe_mensaje(sid):
            return []  # Meta reintenta si no recibe el 200 a tiempo
        crudo = datos.get("de", "")
        telefono = crudo if crudo.startswith(SIMULADO) else whatsapp.normalizar(crudo)
        texto = (datos.get("texto") or "").strip()
        tipo = datos.get("tipo") or "texto"
        # En `media_url` queda el id del adjunto en WhatsApp (se baja con el token)
        media_url = datos.get("adjunto") or None
        mime = datos.get("mime") or ""

        especialista = self._repo.especialista_por_telefono(telefono)
        rol = especialista["rol"] if especialista else None
        entrante = self._repo.guardar_mensaje({
            "sid": sid, "direccion": "entrante", "telefono": telefono, "rol": rol, "tipo": tipo,
            "texto": texto, "media_url": media_url, "hallazgo_id": None, "cambio_id": None,
            "estado": "recibido", "requiere_acuse": False, "acusado_en": None, "recordado_en": None})
        self._repo.registrar_evento("mensaje_recibido", rol or "desconocido", adjunto=media_url,
                                    detalle={"canal": "whatsapp", "tipo": tipo, "texto": texto})

        def responder(cuerpo: str, tipo_salida: str = "respuesta") -> list[dict]:
            return [self._enviar(telefono, rol, tipo_salida, cuerpo)]

        # 1. Registro: el QR deja escrito "Soy calculista"
        nuevo_rol = whatsapp.rol_declarado(texto) if (rol is None or _DICE_ROL.match(texto)) else None
        if nuevo_rol == "coordinador" and not coordinador_autorizado(telefono):
            log.warning("Intento de registrarse como coordinador desde un teléfono no autorizado")
            return responder("El rol de coordinador solo se asigna desde el proyecto. " + PEDIR_ROL,
                             "bienvenida")
        if nuevo_rol:
            self._repo.registrar_especialista(nuevo_rol, telefono, datos.get("nombre") or None)
            self._repo.registrar_evento("especialista_registrado", nuevo_rol, detalle={"canal": "whatsapp"})
            rol = nuevo_rol
            return responder(
                f"Listo, quedaste como {whatsapp.ROLES[nuevo_rol].lower()} del proyecto. "
                "Te avisaré solo de los cambios que te afecten. Para informar un cambio, "
                "mándame un audio o un texto.", "bienvenida")
        if rol is None:
            return responder(PEDIR_ROL, "bienvenida")

        # 2. Acuse de recibo
        if tipo == "texto" and _ACUSE.match(texto):
            return responder(self._acusar(telefono, rol))

        # 3. Foto: evidencia, no se interpreta
        if tipo == "foto":
            self._repo.registrar_evento("foto_recibida", rol, adjunto=media_url,
                                        detalle={"pie": texto})
            if not texto:
                return responder("Foto guardada como evidencia en la bitácora del proyecto.")

        # 4. Audio: a texto
        if tipo == "audio":
            texto = self._transcribir(media_url, mime) or ""
            if not texto:
                return responder("Recibí tu audio y quedó guardado en la bitácora, pero no pude "
                                 "transcribirlo. ¿Me lo escribes en un mensaje?")
            self._repo.actualizar_mensaje(entrante["id"], {"texto": texto})
            self._repo.registrar_evento("audio_transcrito", rol, adjunto=media_url,
                                        detalle={"texto": texto})
        if not texto:
            return responder("No pude leer ese mensaje. Mándame un audio o un texto.")

        # 5. Lo demás lo conversa el agente
        origen = "whatsapp_audio" if tipo == "audio" else "whatsapp_texto"
        try:
            respuesta = interprete.responder(
                texto, rol, self._historial(telefono, entrante["id"]),
                self._herramientas(rol, self._relato(telefono, texto), origen),
                cliente=self._cliente_agente)
        except Exception as e:  # la API del modelo falla: el mensaje ya está guardado
            log.warning("El agente falló: %s", type(e).__name__)
            self._repo.registrar_evento("agente_fallo", "agente", detalle={"error": type(e).__name__})
            respuesta = interprete.SIN_AGENTE
        return responder(respuesta)

    def _acusar(self, telefono: str, rol: str) -> str:
        pendientes = [m for m in self._repo.listar_mensajes(500, telefono)
                      if m["direccion"] == "saliente" and m.get("requiere_acuse")
                      and not m.get("acusado_en")]
        if not pendientes:
            return "Recibido. No tenías avisos pendientes de confirmar."
        for m in pendientes:
            self._repo.actualizar_mensaje(m["id"], {"acusado_en": _ahora().isoformat()})
            self._repo.registrar_evento("acuse_recibido", rol, m.get("hallazgo_id"),
                                        {"tipo": m["tipo"]}, cambio_id=m.get("cambio_id"))
        refs = ", ".join(sorted({m.get("cambio_id") or m.get("hallazgo_id") or "" for m in pendientes}))
        return f"Gracias. Quedó registrado tu acuse de recibo de {refs}."

    def _transcribir(self, media_url: str | None, mime: str) -> str | None:
        if not media_url or not transcripcion.disponible():
            return None
        try:
            audio, tipo = whatsapp.descargar_adjunto(media_url)
        except Exception as e:
            log.warning("No se pudo bajar el audio: %s", type(e).__name__)
            return None
        return transcripcion.transcribir(audio, mime or tipo)

    def _historial(self, telefono: str, excluir_id: int) -> list[dict]:
        recientes = [m for m in self._repo.listar_mensajes(TURNOS_HISTORIAL + 1, telefono)
                     if m["id"] != excluir_id and m.get("texto")]
        return [{"role": "user" if m["direccion"] == "entrante" else "assistant",
                 "content": m["texto"]} for m in reversed(recientes[:TURNOS_HISTORIAL])]

    def _relato(self, telefono: str, texto: str) -> str:
        """El texto del cambio para la bitácora: las palabras del especialista,
        tal cual, de los últimos minutos. Si el cambio se cerró respondiendo
        una pregunta ("Sí, la del piso 3"), queda también lo que dijo antes."""
        desde = _ahora() - VENTANA_RELATO
        previos = [m["texto"] for m in self._repo.listar_mensajes(TURNOS_HISTORIAL * 2, telefono)
                   if m["direccion"] == "entrante" and m.get("texto")
                   and not (_DICE_ROL.match(m["texto"]) or _ACUSE.match(m["texto"]))  # trámites
                   and datetime.fromisoformat(m["creado_en"]) >= desde]
        partes: list[str] = []
        for t in reversed(previos[:MAX_RELATO]):  # del más antiguo al actual
            if t.strip() and t.strip() not in partes:
                partes.append(t.strip())
        if texto.strip() and texto.strip() not in partes:
            partes.append(texto.strip())
        return " / ".join(partes) or texto

    def _herramientas(self, rol: str, texto: str, origen: str) -> dict[str, Callable[[dict], dict]]:
        """Lo que el agente puede hacer. El autor y el origen del cambio los
        fija el servidor (el rol registrado), nunca el modelo."""
        repo = self._repo

        def buscar_elementos(a: dict) -> dict:
            return elementos.buscar(repo.listar_hallazgos(), a.get("clase"), a.get("piso"),
                                    a.get("especialidad"), a.get("hallazgo_id"), a.get("alias"))

        def registrar_cambio(a: dict) -> dict:
            cambio = {"origen": origen, "autor": rol, "texto": texto,
                      "elementos": [str(a["elemento"])], "propiedad": str(a["propiedad"]),
                      "valor": float(a["valor"]), "revision": f"{rol}-B"}
            try:
                r = self._aplicar_cambio(cambio)
            except Exception as e:
                # No se pudo pasar por el motor: el cambio queda anotado para el coordinador
                motivo = str(getattr(e, "detail", "") or e)
                repo.registrar_evento("cambio_pendiente", rol,
                                      detalle={"cambio": {**cambio, "id": None}, "motivo": motivo})
                raise RuntimeError(f"El motor no pudo aplicar el cambio: {motivo}") from e
            nuevos = r["hallazgos"]
            return {"cambio_id": r["cambio"]["id"], "conflictos_nuevos": len(nuevos),
                    "afectados": r["afectados"], "hallazgos": [h["id"] for h in nuevos[:5]],
                    "mayor_cruce_m": max((h.get("evidencia", {}).get("penetracion_m", 0)
                                          for h in nuevos), default=0)}

        def ver_pendientes(_: dict) -> dict:
            propios = sorted((h for h in repo.listar_hallazgos()
                              if h.get("responsable") == rol and h["estado"] in ABIERTOS),
                             key=lambda h: int(h["id"][2:]))
            return {"total": len(propios),
                    "primeros": [{k: h.get(k) for k in ("id", "tipo", "piso", "severidad", "estado")}
                                 for h in propios[:8]]}

        def responder_consulta(a: dict) -> dict:
            hid = str(a["hallazgo_id"]).upper()
            h = repo.obtener_hallazgo(hid)
            if h is None:
                raise LookupError(f"No existe el hallazgo {hid}")
            if h.get("responsable") != rol:
                raise PermissionError(f"{hid} lo responde {h.get('responsable')}, no {rol}")
            repo.actualizar_hallazgo(hid, {"estado": "respondido", "respuesta": str(a["respuesta"])})
            repo.registrar_evento("hallazgo_respondido", rol, hid, {"respuesta": str(a["respuesta"])})
            return {"hallazgo_id": hid, "estado": "respondido"}

        return {"buscar_elementos": buscar_elementos, "registrar_cambio": registrar_cambio,
                "ver_pendientes": ver_pendientes, "responder_consulta": responder_consulta}
