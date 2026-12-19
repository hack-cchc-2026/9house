"""Bitácora de cambios: el respaldo para cobrar un adicional.

Por cada cambio junta quién lo pidió y cómo (audio o texto), a quién se
avisó, quién acusó recibo y qué hallazgos aprobó o descartó el coordinador.
Todo sale de lo ya guardado (cambios y eventos); aquí no se escribe nada.
"""
from __future__ import annotations


def _hito(evento: dict, **extra) -> dict:
    return {"actor": evento["actor"], "en": evento["creado_en"], **extra}


def armar(cambios: list[dict], eventos: list[dict]) -> list[dict]:
    """Un registro por cambio, el más nuevo primero. `eventos` puede venir en
    cualquier orden; los hitos de cada registro quedan en orden cronológico."""
    cronologicos = sorted(eventos, key=lambda e: e["creado_en"])
    registros = []
    for c in cambios:
        generados = set(c.get("hallazgos_generados") or [])
        propios = [e for e in cronologicos
                   if e.get("cambio_id") == c["id"] or e.get("hallazgo_id") in generados]
        avisos = [e for e in propios if e["tipo"] == "aviso_enviado"]
        afectados = sorted({r for e in avisos for r in e["detalle"].get("afectados", [])})
        registros.append({
            "id": c["id"],
            "texto": c.get("texto", ""),
            "pidio": c.get("autor"),
            "origen": c.get("origen"),
            "en": c.get("creado_en"),
            "elementos": c.get("elementos", []),
            "propiedad": c.get("propiedad"),
            "valor": c.get("valor"),
            "hallazgos": sorted(generados, key=lambda h: int(h[2:])),
            "afectados": afectados,
            "avisos_entregados": sum(e["detalle"].get("entregados", 0) for e in avisos),
            "acuses": [_hito(e) for e in propios if e["tipo"] == "acuse_recibido"],
            "recordatorios": [_hito(e) for e in propios if e["tipo"] == "recordatorio_enviado"],
            "aprobados": [_hito(e, hallazgo=e["hallazgo_id"]) for e in propios
                          if e["tipo"] == "hallazgo_aprobado"],
            "descartados": [_hito(e, hallazgo=e["hallazgo_id"], motivo=e["detalle"].get("motivo"))
                            for e in propios if e["tipo"] == "hallazgo_descartado"],
        })
    return registros
