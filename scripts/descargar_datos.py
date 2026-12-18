"""Descarga los modelos BIM4LCA (Nordic Innovation, CC BY-SA 4.0) y lista los IFC.

Uso: python scripts/descargar_datos.py
"""
import zipfile
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
DESCARGAS = RAIZ / "data" / "_descargas"
DESTINO = RAIZ / "data" / "ifc" / "original"
ZIPS = {
    "ARCH": "https://www.nordicsustainableconstruction.com/Media/638593249820446520/ARCH.zip",
    "STRUCTURAL": "https://www.nordicsustainableconstruction.com/Media/638615141390369983/STRUCTURAL.zip",
    "HVAC": "https://www.nordicsustainableconstruction.com/Media/638596535832776143/HVAC.zip",
}


def bajar(nombre: str, url: str) -> Path:
    DESCARGAS.mkdir(parents=True, exist_ok=True)
    zp = DESCARGAS / f"{nombre}.zip"
    if zp.exists():
        print(f"{nombre}: ya descargado")
        return zp
    print(f"{nombre}: descargando...")
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(zp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    return zp


def main():
    for nombre, url in ZIPS.items():
        zp = bajar(nombre, url)
        with zipfile.ZipFile(zp) as z:
            ifcs = [n for n in z.namelist() if n.lower().endswith(".ifc")]
            for n in ifcs:
                destino = DESTINO / nombre / Path(n).name
                destino.parent.mkdir(parents=True, exist_ok=True)
                if not destino.exists():
                    destino.write_bytes(z.read(n))
            print(f"{nombre}: {len(ifcs)} IFC")
            for n in ifcs:
                print("   ", n)
    print("\nRevisa la lista y quédate con los del edificio de OFICINAS (no el residencial).")


if __name__ == "__main__":
    main()
