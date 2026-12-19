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

CMD ["./scripts/arranque_servidor.sh"]
