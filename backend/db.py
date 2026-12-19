"""Acceso a datos de Compatibiliza.

Dos implementaciones con la misma interfaz:
- RepoSupabase: si existen SUPABASE_URL y SUPABASE_SERVICE_KEY (producción).
- RepoMemoria: si no, usa los ejemplos de contrato/ejemplos (nadie queda bloqueado).

Las rutas de la API dependen solo de la interfaz Repo, nunca del almacenamiento.
"""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLOS = RAIZ / "contrato" / "ejemplos"
PROYECTO_DEMO = "BIM4LCA oficinas"
TAMANO_PAGINA = 1000  # máximo de filas que entrega PostgREST por consulta

log = logging.getLogger("compatibiliza.db")


class Repo(Protocol):
    modo: str

    def listar_hallazgos(self) -> list[dict]: ...
    def obtener_hallazgo(self, hid: str) -> dict | None: ...
    def actualizar_hallazgo(self, hid: str, cambios: dict) -> dict | None: ...
    def registrar_evento(self, tipo: str, actor: str, hallazgo_id: str | None = None,
                         detalle: dict | None = None, cambio_id: str | None = None,
                         adjunto: str | None = None) -> None: ...
    def listar_eventos(self, limite: int = 50) -> list[dict]: ...
    def insertar_hallazgos(self, hallazgos: list[dict]) -> None: ...
    def guardar_cambio(self, cambio: dict) -> None: ...
    def contar_cambios(self) -> int: ...
    def listar_cambios(self, limite: int = 50) -> list[dict]: ...
    # Canales (WhatsApp): quién es quién y qué se dijo. Datos personales de
    # la demo: borrar_datos_personales() los elimina al terminar.
    def registrar_especialista(self, rol: str, telefono: str, nombre: str | None = None) -> dict: ...
    def especialista_por_telefono(self, telefono: str) -> dict | None: ...
    def listar_especialistas(self, rol: str | None = None) -> list[dict]: ...
    def guardar_mensaje(self, mensaje: dict) -> dict: ...
    def actualizar_mensaje(self, mid: int, cambios: dict) -> None: ...
    def listar_mensajes(self, limite: int = 100, telefono: str | None = None) -> list[dict]: ...
    def existe_mensaje(self, sid: str) -> bool: ...
    def borrar_datos_personales(self) -> int: ...


def cargar_ejemplos(prefijo: str) -> list[dict]:
    return [json.loads(f.read_text(encoding="utf-8"))
            for f in sorted(EJEMPLOS.glob(f"{prefijo}_*.json"))]


def hallazgos_iniciales() -> list[dict]:
    """Los detectados por el motor (scripts/detectar.py) si existen; si no, los ejemplos."""
    detectados = RAIZ / "data" / "hallazgos.json"
    if detectados.exists():
        return json.loads(detectados.read_text(encoding="utf-8"))
    return cargar_ejemplos("hallazgo")


def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat()


class RepoMemoria:
    modo = "memoria"

    def __init__(self) -> None:
        self._hallazgos = {h["id"]: h for h in hallazgos_iniciales()}
        self._eventos: list[dict] = []
        self._cambios: dict[str, dict] = {}
        self._especialistas: dict[str, dict] = {}
        self._mensajes: list[dict] = []

    def listar_hallazgos(self) -> list[dict]:
        return list(self._hallazgos.values())

    def obtener_hallazgo(self, hid: str) -> dict | None:
        return self._hallazgos.get(hid)

    def actualizar_hallazgo(self, hid: str, cambios: dict) -> dict | None:
        actual = self._hallazgos.get(hid)
        if actual is None:
            return None
        nuevo = {**actual, **cambios}
        self._hallazgos = {**self._hallazgos, hid: nuevo}
        return nuevo

    def registrar_evento(self, tipo, actor, hallazgo_id=None, detalle=None,
                         cambio_id=None, adjunto=None) -> None:
        evento = {"tipo": tipo, "actor": actor, "hallazgo_id": hallazgo_id,
                  "cambio_id": cambio_id, "adjunto": adjunto,
                  "detalle": detalle or {}, "creado_en": _ahora()}
        self._eventos = [evento, *self._eventos]

    def listar_eventos(self, limite: int = 50) -> list[dict]:
        return self._eventos[:limite]

    def insertar_hallazgos(self, hallazgos: list[dict]) -> None:
        self._hallazgos = {**self._hallazgos, **{h["id"]: h for h in hallazgos}}

    def guardar_cambio(self, cambio: dict) -> None:
        anterior = self._cambios.get(cambio["id"], {})
        self._cambios = {**self._cambios, cambio["id"]: {
            **cambio, "creado_en": anterior.get("creado_en") or _ahora()}}

    def contar_cambios(self) -> int:
        return len(self._cambios)

    def listar_cambios(self, limite: int = 50) -> list[dict]:
        return sorted(self._cambios.values(), key=lambda c: c["creado_en"], reverse=True)[:limite]

    def registrar_especialista(self, rol, telefono, nombre=None) -> dict:
        esp = {"rol": rol, "telefono": telefono, "nombre": nombre, "creado_en": _ahora()}
        self._especialistas = {**self._especialistas, telefono: esp}
        return esp

    def especialista_por_telefono(self, telefono) -> dict | None:
        return self._especialistas.get(telefono)

    def listar_especialistas(self, rol=None) -> list[dict]:
        return [e for e in self._especialistas.values() if rol is None or e["rol"] == rol]

    def guardar_mensaje(self, mensaje) -> dict:
        nuevo = {**mensaje, "id": len(self._mensajes) + 1, "creado_en": _ahora()}
        self._mensajes = [nuevo, *self._mensajes]
        return nuevo

    def actualizar_mensaje(self, mid, cambios) -> None:
        self._mensajes = [{**m, **cambios} if m["id"] == mid else m for m in self._mensajes]

    def listar_mensajes(self, limite=100, telefono=None) -> list[dict]:
        return [m for m in self._mensajes
                if telefono is None or m.get("telefono") == telefono][:limite]

    def existe_mensaje(self, sid) -> bool:
        return any(m.get("sid") == sid for m in self._mensajes)

    def borrar_datos_personales(self) -> int:
        n = len(self._especialistas)
        self._especialistas, self._mensajes = {}, []
        return n


class RepoSupabase:
    modo = "supabase"

    def __init__(self, url: str, llave: str, proyecto: str = PROYECTO_DEMO) -> None:
        from supabase import create_client

        self._db = create_client(url, llave)
        filas = self._db.table("proyectos").select("id").eq("nombre", proyecto).execute().data
        if not filas:
            raise RuntimeError(f"No existe el proyecto {proyecto!r} en Supabase. Corre: make sembrar")
        self._proyecto_id = filas[0]["id"]

    def _hallazgos(self):
        return self._db.table("hallazgos")

    def listar_hallazgos(self) -> list[dict]:
        # PostgREST corta en 1.000 filas por consulta: se pide por páginas.
        filas: list[dict] = []
        while True:
            pagina = (self._hallazgos().select("datos").eq("proyecto_id", self._proyecto_id)
                      .order("id").range(len(filas), len(filas) + TAMANO_PAGINA - 1).execute().data)
            filas = [*filas, *pagina]
            if len(pagina) < TAMANO_PAGINA:
                return [f["datos"] for f in filas]

    def obtener_hallazgo(self, hid: str) -> dict | None:
        filas = (self._hallazgos().select("datos")
                 .eq("proyecto_id", self._proyecto_id).eq("id", hid).execute().data)
        return filas[0]["datos"] if filas else None

    def actualizar_hallazgo(self, hid: str, cambios: dict) -> dict | None:
        actual = self.obtener_hallazgo(hid)
        if actual is None:
            return None
        nuevo = {**actual, **cambios}
        columnas = {k: nuevo[k] for k in ("estado", "responsable", "severidad") if k in nuevo}
        (self._hallazgos().update({**columnas, "datos": nuevo})
         .eq("proyecto_id", self._proyecto_id).eq("id", hid).execute())
        return nuevo

    def registrar_evento(self, tipo, actor, hallazgo_id=None, detalle=None,
                         cambio_id=None, adjunto=None) -> None:
        self._db.table("eventos").insert({
            "proyecto_id": self._proyecto_id, "tipo": tipo, "actor": actor,
            "hallazgo_id": hallazgo_id, "cambio_id": cambio_id, "adjunto": adjunto,
            "detalle": detalle or {},
        }).execute()

    def listar_eventos(self, limite: int = 50) -> list[dict]:
        return (self._db.table("eventos")
                .select("tipo, actor, hallazgo_id, cambio_id, adjunto, detalle, creado_en")
                .eq("proyecto_id", self._proyecto_id)
                .order("creado_en", desc=True).limit(limite).execute().data)

    def insertar_hallazgos(self, hallazgos: list[dict]) -> None:
        filas = [{"id": h["id"], "proyecto_id": self._proyecto_id, "tipo": h["tipo"],
                  "severidad": h["severidad"], "estado": h["estado"],
                  "responsable": h.get("responsable"), "piso": h.get("piso"), "datos": h}
                 for h in hallazgos]
        self._hallazgos().upsert(filas, on_conflict="proyecto_id,id").execute()

    def guardar_cambio(self, cambio: dict) -> None:
        self._db.table("cambios").upsert({
            "id": cambio["id"], "proyecto_id": self._proyecto_id,
            "origen": cambio["origen"], "autor": cambio["autor"],
            "texto": cambio["texto"], "datos": cambio,
        }, on_conflict="proyecto_id,id").execute()

    def contar_cambios(self) -> int:
        return (self._db.table("cambios").select("id", count="exact")
                .eq("proyecto_id", self._proyecto_id).execute().count or 0)

    def listar_cambios(self, limite: int = 50) -> list[dict]:
        filas = (self._db.table("cambios").select("datos, creado_en")
                 .eq("proyecto_id", self._proyecto_id)
                 .order("creado_en", desc=True).limit(limite).execute().data)
        return [{**f["datos"], "creado_en": f["creado_en"]} for f in filas]

    _COLS_ESPECIALISTA = "rol, telefono, nombre, creado_en"

    def registrar_especialista(self, rol, telefono, nombre=None) -> dict:
        # Un teléfono, un rol: volver a escanear otro QR cambia el rol.
        fila = {"proyecto_id": self._proyecto_id, "rol": rol, "telefono": telefono, "nombre": nombre}
        self._db.table("especialistas").upsert(fila, on_conflict="proyecto_id,telefono").execute()
        return {"rol": rol, "telefono": telefono, "nombre": nombre}

    def especialista_por_telefono(self, telefono) -> dict | None:
        filas = (self._db.table("especialistas").select(self._COLS_ESPECIALISTA)
                 .eq("proyecto_id", self._proyecto_id).eq("telefono", telefono).execute().data)
        return filas[0] if filas else None

    def listar_especialistas(self, rol=None) -> list[dict]:
        consulta = (self._db.table("especialistas").select(self._COLS_ESPECIALISTA)
                    .eq("proyecto_id", self._proyecto_id))
        if rol:
            consulta = consulta.eq("rol", rol)
        return consulta.execute().data

    def guardar_mensaje(self, mensaje) -> dict:
        fila = {**mensaje, "proyecto_id": self._proyecto_id}
        guardado = self._db.table("mensajes").insert(fila).execute().data[0]
        return {k: v for k, v in guardado.items() if k != "proyecto_id"}

    def actualizar_mensaje(self, mid, cambios) -> None:
        (self._db.table("mensajes").update(cambios)
         .eq("proyecto_id", self._proyecto_id).eq("id", mid).execute())

    def listar_mensajes(self, limite=100, telefono=None) -> list[dict]:
        consulta = (self._db.table("mensajes")
                    .select("id, sid, direccion, telefono, rol, tipo, texto, media_url, hallazgo_id, "
                            "cambio_id, estado, requiere_acuse, acusado_en, recordado_en, creado_en")
                    .eq("proyecto_id", self._proyecto_id))
        if telefono:
            consulta = consulta.eq("telefono", telefono)
        return consulta.order("id", desc=True).limit(limite).execute().data

    def existe_mensaje(self, sid) -> bool:
        return bool(self._db.table("mensajes").select("id")
                    .eq("proyecto_id", self._proyecto_id).eq("sid", sid).limit(1).execute().data)

    def borrar_datos_personales(self) -> int:
        self._db.table("mensajes").delete().eq("proyecto_id", self._proyecto_id).execute()
        borrados = (self._db.table("especialistas").delete()
                    .eq("proyecto_id", self._proyecto_id).execute().data)
        return len(borrados or [])


def crear_repo() -> Repo:
    url, llave = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_KEY")
    if url and llave:
        log.info("Datos en Supabase")
        return RepoSupabase(url, llave)
    log.warning("Sin SUPABASE_URL/SUPABASE_SERVICE_KEY: datos en memoria (se pierden al reiniciar)")
    return RepoMemoria()
