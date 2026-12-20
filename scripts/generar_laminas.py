"""Genera las láminas PDF de la fase 9: cuadros de vanos de arquitectura.

L-ARQ-001: cuadro fiel al modelo (no debe generar hallazgos).
L-ARQ-002: dos medidas plantadas que no calzan con el modelo (vano_distinto).

Las medidas salen de las puertas reales del IFC de arquitectura, así la
lámina fiel calza de verdad y los errores plantados quedan documentados.
"""
from __future__ import annotations

import glob
import sys
from pathlib import Path

import ifcopenshell
import ifcopenshell.util.element as ue
from fpdf import FPDF

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "data" / "laminas"

# Errores plantados en L-ARQ-002: índice de fila -> (campo, delta_mm)
PLANTADOS = {1: ("ancho_mm", +90), 4: ("alto_mm", -100)}


def filas_desde_ifc() -> list[dict]:
    ruta = next(r for r in sorted(glob.glob(str(RAIZ / "data/ifc/demo/*.ifc")))
                if "ARK" in r.upper() or "ARCH" in r.upper())
    modelo = ifcopenshell.open(ruta)
    filas = []
    for p in modelo.by_type("IfcDoor"):
        contenedor = ue.get_container(p)
        if not contenedor or contenedor.Name != "Level_01":
            continue
        filas.append({
            "codigo": p.Tag, "tipo": (p.Name or "").split(":")[0], "piso": "N1",
            "ancho_mm": round(p.OverallWidth), "alto_mm": round(p.OverallHeight),
        })
        if len(filas) == 8:
            break
    return filas


def escribir_lamina(nombre: str, titulo: str, filas: list[dict]) -> Path:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 10, "Edificio de oficinas BIM4LCA - Arquitectura",
             new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 11)
    pdf.cell(0, 8, f"Lamina {nombre} - {titulo}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("helvetica", "B", 10)
    anchos = (35, 45, 25, 35, 35)
    for texto, w in zip(("Codigo", "Tipo", "Piso", "Ancho (mm)", "Alto (mm)"), anchos):
        pdf.cell(w, 8, texto, border=1)
    pdf.ln()
    pdf.set_font("helvetica", "", 10)
    for f in filas:
        for clave, w in zip(("codigo", "tipo", "piso", "ancho_mm", "alto_mm"), anchos):
            pdf.cell(w, 8, str(f[clave]), border=1)
        pdf.ln()
    pdf.ln(6)
    pdf.set_font("helvetica", "I", 9)
    pdf.cell(0, 6, "Cuadro de vanos - puertas del primer piso. Medidas en milimetros.")
    destino = DESTINO / f"{nombre}.pdf"
    pdf.output(str(destino))
    return destino


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    filas = filas_desde_ifc()
    if len(filas) < len(PLANTADOS) + 1:
        sys.exit("No hay suficientes puertas en Level_01")
    escribir_lamina("L-ARQ-001", "Cuadro de vanos rev C (fiel al modelo)", filas)
    alteradas = [dict(f) for f in filas]
    for i, (campo, delta) in PLANTADOS.items():
        alteradas[i][campo] += delta
        print(f"Plantado en L-ARQ-002: vano {alteradas[i]['codigo']} "
              f"{campo} {filas[i][campo]} -> {alteradas[i][campo]}")
    escribir_lamina("L-ARQ-002", "Cuadro de vanos rev D", alteradas)
    print(f"Láminas en {DESTINO}")


if __name__ == "__main__":
    main()
