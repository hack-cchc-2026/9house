"""GET /hallazgos.bcf y GET /informe.pdf. No necesitan los IFC: corren siempre."""
import io
import os
import xml.etree.ElementTree as ET
import zipfile

os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_KEY"] = ""
os.environ["API_KEY"] = ""

from fastapi.testclient import TestClient  # noqa: E402

from backend.app import app  # noqa: E402

cliente = TestClient(app)


def test_bcf_es_un_zip_valido_con_topics():
    r = cliente.get("/hallazgos.bcf?limite=5")
    assert r.status_code == 200
    z = zipfile.ZipFile(io.BytesIO(r.content))
    assert z.testzip() is None
    nombres = z.namelist()
    assert "bcf.version" in nombres
    markups = [n for n in nombres if n.endswith("markup.bcf")]
    assert len(markups) == 5

    # El topic parsea y apunta a los GlobalIds del hallazgo
    markup = ET.fromstring(z.read(markups[0]))
    topic = markup.find("Topic")
    assert topic.get("Guid") and topic.find("Title").text.startswith("H-")
    carpeta = markups[0].split("/")[0]
    vista = ET.fromstring(z.read(f"{carpeta}/viewpoint.bcfv"))
    componentes = vista.findall(".//Selection/Component")
    assert componentes and all(c.get("IfcGuid") for c in componentes)
    # Exportar dos veces da los mismos guids (reproducible)
    assert cliente.get("/hallazgos.bcf?limite=5").content == r.content


def test_informe_pdf_se_genera():
    r = cliente.get("/informe.pdf")
    assert r.status_code == 200
    assert r.content.startswith(b"%PDF") and len(r.content) > 2000
    assert r.headers["content-type"] == "application/pdf"
