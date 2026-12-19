"""Verifica una alternativa del catálogo: la aplica en una COPIA y re-detecta.

Catálogo cerrado (contrato): subir_ducto y desviar_ducto mueven el elemento
de clima del hallazgo; bajar_cielo mueve el covering. pasada_con_refuerzo no
se aplica: solo se propone y requiere calculista.

Devuelve si la alternativa RESUELVE el choque original y qué choques nuevos
genera contra todo lo cercano (las tres especialidades), más la regla de
altura mínima cuando se baja un cielo. Nada se persiste aquí.
"""
from __future__ import annotations

import math
import threading
from pathlib import Path

from .choques import TIPOS_POR_ESPECIALIDAD
from .ingesta import piso_de, tabla_pisos
from .reglas import ALTURA_MIN_M, _piso_bajo
from .cambios import (_caja_elemento, _desplazar, abrir, candidatos_cerca,
                      choques_entre, localizar, rutas_con_revision)

# qué mueve cada acción y hacia dónde fuerza el dz
ACCIONES = {
    "subir_ducto": ("clima", +1),
    "desviar_ducto": ("clima", None),   # dx/dy/dz tal como vengan
    "bajar_cielo": ("arquitectura", -1),
}
HOLGURA_M = 0.05  # aire que se deja al despejar un choque
DESPLAZAMIENTO_MAX_M = 10.0
# Las verificaciones van de a una: mutan el modelo cacheado y lo restauran,
# y dos a la vez se pisarían el placement. ponytail: un lock global basta
# para la demo; paralelismo real = copias por request.
_CANDADO = threading.Lock()


def _dz_automatico(accion: str, caja_movil, caja_fija) -> float:
    """El dz exacto que despeja el choque, calculado de las cajas:
    subir_ducto deja el piso del móvil sobre el techo del obstáculo;
    desviar_ducto (sin parámetros) lo pasa por debajo, el caso real
    de un ducto que esquiva una viga y el cielo lo tapa.
    ponytail: con cajas globales; en una viga inclinada el valor es
    conservador y hasta puede cambiar de signo, pero la verificación
    posterior es la que manda."""
    if accion == "subir_ducto":
        return float(caja_fija[1][2] - caja_movil[0][2]) + HOLGURA_M
    return -(float(caja_movil[1][2] - caja_fija[0][2]) + HOLGURA_M)


def verificar(hallazgo: dict, alternativa: dict, carpeta: Path | None = None) -> dict:
    accion = alternativa["accion"]
    if accion == "pasada_con_refuerzo":
        raise ValueError("pasada_con_refuerzo no se verifica: requiere calculista")
    if accion not in ACCIONES:
        raise ValueError(f"Acción {accion!r} fuera del catálogo {sorted(ACCIONES)}")
    esp_objetivo, signo = ACCIONES[accion]
    params = alternativa.get("parametros", {})
    dx = float(params.get("dx_m", 0))
    dy = float(params.get("dy_m", 0))
    dz = float(params.get("dz_m", 0))
    # NaN/inf romperían la geometría en silencio y el resultado saldría "resuelve"
    if not all(math.isfinite(v) and abs(v) <= DESPLAZAMIENTO_MAX_M for v in (dx, dy, dz)):
        raise ValueError(f"Desplazamiento no finito o mayor a {DESPLAZAMIENTO_MAX_M} m")
    if signo is not None:
        dz = signo * abs(dz)

    rutas = rutas_con_revision(hallazgo, carpeta)

    # El elemento que se mueve: el del hallazgo que vive en la especialidad
    # de la acción; los demás gids del hallazgo son el "choque original".
    gid_movil, otros = None, []
    for gid in hallazgo["elementos"]:
        esp, _, _ = localizar(gid, rutas)
        if esp == esp_objetivo and gid_movil is None:
            gid_movil = gid
        else:
            otros.append(gid)
    if gid_movil is None:
        raise LookupError(f"El hallazgo no tiene elementos de {esp_objetivo}")

    # Sin dz en los parámetros, el motor lo calcula de la geometría: el "a ojo"
    # no despeja nada (la penetración reportada no mide el solape vertical).
    if not any((dx, dy, dz)):
        if not otros:
            raise ValueError("La alternativa no trae desplazamiento (dx_m/dy_m/dz_m)")
        esp_fijo, modelo_fijo, fijo = localizar(otros[0], rutas)
        esp_m, modelo_m, movil = localizar(gid_movil, rutas)
        dz = round(_dz_automatico(accion, _caja_elemento(modelo_m, movil),
                                  _caja_elemento(modelo_fijo, fijo)), 3)

    # Se mueve el elemento EN el modelo cacheado y se restaura al final:
    # copiar y re-parsear el IFC de clima (329 MB) costaba ~25 s por
    # verificación; esto baja a lo que tarda la geometría local. El único
    # cambio es el RelativePlacement, que _desplazar reemplaza por un clon,
    # así que restaurar es reasignar el original en el finally.
    modelo = abrir(rutas[esp_objetivo])
    elemento = modelo.by_guid(gid_movil)
    with _CANDADO:
        placement_original = elemento.ObjectPlacement.RelativePlacement
        _desplazar(modelo, elemento, dx, dy, dz)
        try:
            # Choques del elemento movido contra TODO lo cercano, las tres
            # especialidades (la propia también: un ducto puede chocar otro ducto).
            lo, hi = _caja_elemento(modelo, elemento)
            grupos, modelos = [], {}
            for esp, ruta in rutas.items():
                m = abrir(ruta)
                modelos[esp] = m
                cerca = candidatos_cerca(m, TIPOS_POR_ESPECIALIDAD[esp], lo, hi,
                                         excluir={gid_movil})
                grupos.append((m, cerca))
            choques = choques_entre(modelo, elemento, grupos)
        finally:
            elemento.ObjectPlacement.RelativePlacement = placement_original

    pisos = tabla_pisos(modelos)
    resuelve = not any(c["gid"] in otros for c in choques)
    nuevos = [c for c in choques if c["gid"] not in otros]
    detalle = [{**c, "piso": piso_de(c["posicion"][2], pisos)} for c in nuevos]

    # Regla extra al bajar un cielo: no violar la altura mínima libre.
    if accion == "bajar_cielo":
        elev, piso = _piso_bajo(float(lo[2]), pisos)
        altura_libre = float(lo[2]) - elev
        if altura_libre < ALTURA_MIN_M:
            resuelve = False
            detalle.append({"gid": gid_movil, "regla": "cielo_bajo_altura",
                            "altura_libre_m": round(altura_libre, 2), "piso": piso})

    return {"accion": accion, "elemento": gid_movil,
            "parametros": {"dx_m": dx, "dy_m": dy, "dz_m": dz},
            "resuelve": resuelve, "choques_nuevos": len(detalle), "detalle": detalle}
