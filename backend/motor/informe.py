"""Informe PDF del proyecto: resumen de hallazgos, prioridades y bitácora.

Una página ejecutiva con fpdf2 (pura Python). Las fuentes core cubren
latin-1, suficiente para el español.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone

from fpdf import FPDF
from fpdf.enums import XPos, YPos

ANCHO = 190  # área útil en mm con márgenes por defecto


def _fila(pdf: FPDF, celdas: list[tuple[str, float]], alto=6, negrita=False, relleno=False):
    pdf.set_font("helvetica", "B" if negrita else "", 8.5)
    for texto, ancho in celdas:
        pdf.cell(ancho, alto, texto, border="B", fill=relleno)
    pdf.ln(alto)


def generar(proyecto: str, hallazgos: list[dict], eventos: list[dict]) -> bytes:
    activos = [h for h in hallazgos if h["estado"] != "descartado"]
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=12)
    pdf.add_page()

    pdf.set_font("helvetica", "B", 16)
    pdf.cell(ANCHO, 9, "Compatibiliza · Informe de coordinación", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("helvetica", "", 10)
    fecha = datetime.now(timezone.utc).strftime("%d-%m-%Y %H:%M UTC")
    pdf.cell(ANCHO, 6, f"Proyecto: {proyecto} · {fecha}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)

    # Resumen por tipo y severidad
    por_tipo = Counter(h["tipo"] for h in activos)
    por_sev = Counter(h["severidad"] for h in activos)
    por_estado = Counter(h["estado"] for h in hallazgos)
    pdf.set_font("helvetica", "B", 11)
    pdf.cell(ANCHO, 7, f"{len(activos)} hallazgos activos", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("helvetica", "", 9)
    pdf.cell(ANCHO, 5, " · ".join(f"{t}: {n}" for t, n in por_tipo.most_common()), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(ANCHO, 5, "Severidad  " + " · ".join(f"{s}: {n}" for s, n in por_sev.most_common())
             + "      Estados  " + " · ".join(f"{e}: {n}" for e, n in por_estado.most_common()),
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)

    # Los hallazgos que encabezan la bandeja
    pdf.set_font("helvetica", "B", 11)
    pdf.cell(ANCHO, 7, "Prioridades", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_fill_color(240, 240, 240)
    anchos = [("Id", 16), ("Tipo", 36), ("Piso", 14), ("Sev.", 14), ("Resp.", 24),
              ("Estado", 22), ("Mejor alternativa", 64)]
    _fila(pdf, anchos, negrita=True, relleno=True)
    for h in activos[:20]:
        alts = [a for a in (h.get("alternativas") or []) if a.get("resuelve")]
        mejor = min(alts, key=lambda a: a.get("costo_clp") or 9e12) if alts else None
        texto_alt = (f"{mejor['accion']} · ${mejor.get('costo_clp', 0):,.0f}".replace(",", ".")
                     if mejor else "-")
        _fila(pdf, [(h["id"], 16), (h["tipo"], 36), (str(h.get("piso", "")), 14),
                    (h["severidad"], 14), (h.get("responsable", ""), 24),
                    (h["estado"], 22), (texto_alt, 64)])
    pdf.ln(3)

    # Bitácora: el respaldo de lo que pasó
    pdf.set_font("helvetica", "B", 11)
    pdf.cell(ANCHO, 7, "Últimos movimientos de la bitácora", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    for e in eventos[:12]:
        linea = f"{(e.get('creado_en') or '')[:16]}  {e['tipo']} · {e.get('actor', '')}"
        if e.get("hallazgo_id"):
            linea += f" · {e['hallazgo_id']}"
        pdf.set_font("helvetica", "", 8.5)
        pdf.cell(ANCHO, 5, linea, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_y(-18)
    pdf.set_font("helvetica", "I", 8)
    pdf.cell(ANCHO, 5, "Precios de ejemplo. Generado por Compatibiliza: la IA propone, "
                       "el código verifica, la persona aprueba.", align="C")
    return bytes(pdf.output())
