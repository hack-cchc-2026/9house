"""Exporta hallazgos a BCF 2.1: el formato estándar de incidencias BIM.

Un .bcf es un ZIP con un XML de versión y, por hallazgo, una carpeta
{guid}/ con markup.bcf (el topic) y viewpoint.bcfv (los elementos
seleccionados y una cámara mirando el punto del choque). Se genera con
la stdlib: el formato es lo bastante simple como para no sumar una
dependencia.
"""
from __future__ import annotations

import io
import math
import uuid
import zipfile
from datetime import datetime, timezone
from xml.sax.saxutils import escape

ESTADO_BCF = {"propuesto": "Open", "aprobado": "In Progress",
              "enviado": "In Progress", "respondido": "Closed"}
VERSION = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<Version VersionId="2.1"><DetailedVersion>2.1</DetailedVersion></Version>')


def _guid(texto: str) -> str:
    """Guid estable por hallazgo: exportar dos veces da el mismo BCF."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"compatibiliza/{texto}"))


def _markup(h: dict, vp_guid: str, fecha: str) -> str:
    titulo = f"{h['id']} · {h['tipo']} · piso {h.get('piso', '?')}"
    descripcion = h.get("observacion") or h.get("consulta") or ""
    evidencia = ", ".join(f"{k}: {v}" for k, v in (h.get("evidencia") or {}).items()
                          if k != "captura")
    if evidencia:
        descripcion = f"{descripcion}\n{evidencia}".strip()
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<Markup>
  <Topic Guid="{_guid(h["id"])}" TopicType="Clash" TopicStatus="{ESTADO_BCF.get(h["estado"], "Open")}">
    <Title>{escape(titulo)}</Title>
    <CreationDate>{fecha}</CreationDate>
    <CreationAuthor>Compatibiliza</CreationAuthor>
    <AssignedTo>{escape(h.get("responsable", ""))}</AssignedTo>
    <Description>{escape(descripcion)}</Description>
  </Topic>
  <Viewpoints Guid="{vp_guid}">
    <Viewpoint>viewpoint.bcfv</Viewpoint>
  </Viewpoints>
</Markup>'''


def _xyz(tag: str, v) -> str:
    return (f"<{tag}><X>{v[0]:.6f}</X><Y>{v[1]:.6f}</Y><Z>{v[2]:.6f}</Z></{tag}>")


def _viewpoint(h: dict, vp_guid: str) -> str:
    punto = h.get("posicion") or [0, 0, 0]
    ojo = [punto[0] + 6, punto[1] - 6, punto[2] + 4]
    d = [p - o for p, o in zip(punto, ojo)]
    norma = math.sqrt(sum(x * x for x in d)) or 1.0
    d = [x / norma for x in d]
    componentes = "".join(f'<Component IfcGuid="{escape(g)}"/>' for g in h["elementos"])
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<VisualizationInfo Guid="{vp_guid}">
  <Components>
    <Selection>{componentes}</Selection>
    <Visibility DefaultVisibility="true"/>
  </Components>
  <PerspectiveCamera>
    {_xyz("CameraViewPoint", ojo)}
    {_xyz("CameraDirection", d)}
    {_xyz("CameraUpVector", [0, 0, 1])}
    <FieldOfView>60</FieldOfView>
  </PerspectiveCamera>
</VisualizationInfo>'''


def exportar(hallazgos: list[dict]) -> bytes:
    """El ZIP BCF 2.1 con un topic por hallazgo."""
    fecha = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("bcf.version", VERSION)
        for h in hallazgos:
            carpeta = _guid(h["id"])
            vp_guid = _guid(h["id"] + "/vp")
            z.writestr(f"{carpeta}/markup.bcf", _markup(h, vp_guid, fecha))
            z.writestr(f"{carpeta}/viewpoint.bcfv", _viewpoint(h, vp_guid))
    return salida.getvalue()
