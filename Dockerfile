# API de Compatibiliza (FastAPI + IfcOpenShell)
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000

# libgomp1: la necesita el motor de geometría de IfcOpenShell
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt

RUN useradd --create-home app
COPY --chown=app:app --chmod=755 backend backend
COPY --chown=app:app --chmod=755 contrato contrato
COPY --chown=app:app --chmod=644 data/precios_ejemplo.csv data/precios_ejemplo.csv
USER app

EXPOSE 8000
CMD ["sh", "-c", "uvicorn backend.app:app --host 0.0.0.0 --port ${PORT}"]
