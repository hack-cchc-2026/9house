# Servidor del motor: API completa con los IFC (lo que Vercel no puede correr).
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ backend/
COPY contrato/ contrato/
COPY data/precios_ejemplo.csv data/precios_ejemplo.csv
COPY data/hallazgos.json data/hallazgos.json
COPY scripts/arranque_servidor.sh scripts/arranque_servidor.sh
RUN chmod +x scripts/arranque_servidor.sh

# El servidor no corre como root: el código queda de root (solo lectura) y
# data/ es de app, que es donde se escriben modelos bajados y revisiones.
RUN useradd --create-home app && mkdir -p data/ifc/demo data/revisiones && chown -R app:app data
USER app

CMD ["./scripts/arranque_servidor.sh"]
