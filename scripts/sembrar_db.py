"""Siembra Supabase con el proyecto de la demo y los ejemplos del contrato.

Idempotente: se puede correr varias veces (upsert). Necesita SUPABASE_URL y
SUPABASE_SERVICE_KEY en .env. Uso: make sembrar
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv  # noqa: E402
from supabase import create_client  # noqa: E402

from backend.db import PROYECTO_DEMO, cargar_ejemplos, hallazgos_iniciales  # noqa: E402


def main() -> None:
    load_dotenv()
    url, llave = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_KEY")
    if not (url and llave):
        sys.exit("Faltan SUPABASE_URL y SUPABASE_SERVICE_KEY en .env")
    db = create_client(url, llave)

    proyecto = (db.table("proyectos").upsert({"nombre": PROYECTO_DEMO}, on_conflict="nombre")
                .execute().data[0])
    pid = proyecto["id"]

    hallazgos = [{"id": h["id"], "proyecto_id": pid, "tipo": h["tipo"], "severidad": h["severidad"],
                  "estado": h["estado"], "responsable": h.get("responsable"), "piso": h.get("piso"),
                  "datos": h} for h in hallazgos_iniciales()]
    db.table("hallazgos").upsert(hallazgos, on_conflict="proyecto_id,id").execute()

    cambios = [{"id": c["id"], "proyecto_id": pid, "origen": c["origen"], "autor": c["autor"],
                "texto": c["texto"], "datos": c} for c in cargar_ejemplos("cambio")]
    db.table("cambios").upsert(cambios, on_conflict="proyecto_id,id").execute()

    db.table("eventos").insert({"proyecto_id": pid, "tipo": "siembra", "actor": "script",
                                "detalle": {"hallazgos": len(hallazgos), "cambios": len(cambios)}}).execute()
    print(f"Proyecto {PROYECTO_DEMO!r} ({pid}): {len(hallazgos)} hallazgos, {len(cambios)} cambios")


if __name__ == "__main__":
    main()
