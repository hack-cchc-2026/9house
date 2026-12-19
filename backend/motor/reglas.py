"""Reglas de consistencia de fase 2 (criterio, no choque geométrico puro).

- cielo_bajo_altura: altura libre bajo el cielo menor al mínimo habitable.
- vano_distinto: la abertura del muro estructural no calza con la ventana
  o puerta de arquitectura en el mismo lugar.
(muro_sobre_pilar sí es un choque y vive en choques.PAREJAS_CHOQUE.)
"""
from __future__ import annotations

import multiprocessing
import statistics

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.unit
import numpy as np

ALTURA_MIN_M = 2.35
DIF_VANO_M = 0.05
DIF_VANO_MAX_M = 0.50  # sobre esto es convención de modelado, no incompatibilidad
RADIO_PAREO_M = 0.5  # distancia horizontal máxima entre vano y abertura


def _cajas(modelo, elementos) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """{GlobalId: (min_xyz, max_xyz)} en metros, coordenadas de mundo."""
    if not elementos:
        return {}
    ajustes = ifcopenshell.geom.settings()
    ajustes.set("use-world-coords", True)
    it = ifcopenshell.geom.iterator(ajustes, modelo, multiprocessing.cpu_count(),
                                    include=elementos)
    cajas: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    if not it.initialize():
        return cajas
    while True:
        f = it.get()
        v = np.asarray(f.geometry.verts, dtype=np.float64).reshape(-1, 3)
        if len(v):
            cajas[f.guid] = (v.min(axis=0), v.max(axis=0))
        if not it.next():
            break
    return cajas


def _piso_bajo(z: float, pisos) -> tuple[float | None, str]:
    """(elevación, nombre) del piso al que pertenece la cota, como piso_de."""
    elegido: tuple[float | None, str] = (None, "?")
    for elev, nombre in pisos:
        if z >= elev - 0.3:
            elegido = (elev, nombre)
    return elegido


def cielo_bajo_altura(modelos, pisos) -> list[dict]:
    arq = modelos["arquitectura"]
    cielos = [c for c in arq.by_type("IfcCovering") if str(c.PredefinedType) == "CEILING"]
    out = []
    for gid, (lo, hi) in _cajas(arq, cielos).items():
        z = float(lo[2])
        elev, nombre = _piso_bajo(z, pisos)
        if elev is None:
            continue
        altura = z - elev
        if 0.3 < altura < ALTURA_MIN_M:  # bajo 30 cm no es un cielo, es otra cosa
            out.append({
                "tipo": "cielo_bajo_altura", "severidad": "media",
                "elementos": [gid], "especialidades": ["arquitectura"],
                "piso": nombre,
                "posicion": [round(float(v), 2) for v in (lo + hi) / 2],
                "evidencia": {"altura_libre_m": round(altura, 2), "minimo_m": ALTURA_MIN_M},
                "responsable": "arquitectura", "estado": "propuesto",
                "_magnitud": ALTURA_MIN_M - altura,
            })
    return out


def vano_distinto(modelos, pisos) -> list[dict]:
    arq, est = modelos["arquitectura"], modelos["estructura"]
    escala = ifcopenshell.util.unit.calculate_unit_scale(arq)
    vanos = arq.by_type("IfcWindow") + arq.by_type("IfcDoor")
    pares = [(r.RelatedOpeningElement, r.RelatingBuildingElement)
             for r in est.by_type("IfcRelVoidsElement")
             if r.RelatingBuildingElement.is_a("IfcWall")]
    muro_de = {o.GlobalId: m.GlobalId for o, m in pares}
    cajas_abertura = _cajas(est, [o for o, _ in pares])
    cajas_vano = _cajas(arq, vanos)
    ancho_decl = {v.GlobalId: float(v.OverallWidth) * escala
                  for v in vanos if getattr(v, "OverallWidth", None)}

    centros_a = {g: (lo + hi) / 2 for g, (lo, hi) in cajas_abertura.items()}
    centros_v = {g: (lo + hi) / 2 for g, (lo, hi) in cajas_vano.items()}

    def vanos_dentro(gid_a: str) -> int:
        """Cuántas ventanas/puertas caen dentro de la abertura (corrida = varias)."""
        lo_a, hi_a = cajas_abertura[gid_a]
        return sum(bool(np.all(c[:2] >= lo_a[:2] - 0.1) and np.all(c[:2] <= hi_a[:2] + 0.1)
                        and lo_a[2] - 0.3 <= c[2] <= hi_a[2] + 0.3)
                   for c in centros_v.values())

    usadas: set[str] = set()
    pares_medidos = []
    for gid_v, (lo_v, hi_v) in cajas_vano.items():
        c_v = centros_v[gid_v]
        candidatas = [(float(np.hypot(*(centros_a[g][:2] - c_v[:2]))), g)
                      for g in centros_a if g not in usadas
                      and abs(centros_a[g][2] - c_v[2]) < 1.5]
        candidatas = [c for c in candidatas if c[0] < RADIO_PAREO_M]
        if not candidatas:
            continue
        _, gid_a = min(candidatas)
        usadas.add(gid_a)
        if vanos_dentro(gid_a) > 1:
            continue  # abertura corrida para varias ventanas: convención, no hallazgo
        lo_a, hi_a = cajas_abertura[gid_a]
        # ancho = la mayor dimensión horizontal (la menor es el espesor del muro)
        ancho_est = float(max(hi_a[0] - lo_a[0], hi_a[1] - lo_a[1]))
        ancho_arq = ancho_decl.get(gid_v) or float(max(hi_v[0] - lo_v[0], hi_v[1] - lo_v[1]))
        dif = abs(ancho_arq - ancho_est)
        if dif <= DIF_VANO_MAX_M:  # sobre el tope es otra convención (p. ej. puerta+ventana)
            pares_medidos.append((gid_v, gid_a, ancho_arq, ancho_est, dif, c_v, float(lo_v[2])))

    # La abertura estructural suele ser más ancha a propósito (marco + tolerancia).
    # La convención es la mediana del proyecto; el hallazgo es desviarse de ella.
    if len(pares_medidos) < 5:
        convencion = 0.0
    else:
        convencion = round(statistics.median(d for *_, d, _, _ in pares_medidos), 2)

    out = []
    for gid_v, gid_a, ancho_arq, ancho_est, dif, c_v, z_v in pares_medidos:
        desvio = abs(dif - convencion)
        if desvio <= DIF_VANO_M:
            continue
        _, nombre = _piso_bajo(z_v + 0.3, pisos)
        out.append({
            "tipo": "vano_distinto", "severidad": "media",
            "elementos": [gid_v, muro_de[gid_a]],
            "especialidades": ["arquitectura", "estructura"],
            "piso": nombre,
            "posicion": [round(float(x), 2) for x in c_v],
            "evidencia": {"ancho_arquitectura_m": round(ancho_arq, 2),
                          "ancho_estructura_m": round(ancho_est, 2),
                          "convencion_proyecto_m": convencion},
            "responsable": "estructura", "estado": "propuesto",
            "_magnitud": desvio,
        })
    return out


def detectar(modelos, pisos) -> list[dict]:
    return cielo_bajo_altura(modelos, pisos) + vano_distinto(modelos, pisos)
