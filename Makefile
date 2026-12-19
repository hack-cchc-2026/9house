# Compatibiliza · atajos del equipo. Uso: make <objetivo>
PY := .venv/bin/python
PIP := .venv/bin/pip

.PHONY: instalar validar api datos test sembrar web

instalar: ## Crea .venv (Python 3.11+) e instala dependencias de backend y web
	test -d .venv || python3.11 -m venv .venv
	$(PIP) install -q --upgrade pip
	$(PIP) install -q -r backend/requirements-dev.txt
	test ! -f web/package.json || (cd web && npm install)

validar: ## Valida los ejemplos del contrato contra sus esquemas
	$(PY) scripts/validar_contrato.py

api: ## Levanta la API en http://localhost:8000
	$(PY) -m uvicorn backend.app:app --reload

datos: ## Descarga los IFC de BIM4LCA y resume qué trae cada uno
	$(PY) scripts/descargar_datos.py
	$(PY) scripts/inspeccionar.py

test: ## Corre las pruebas
	$(PY) -m pytest -q

sembrar: ## Carga el proyecto y los ejemplos del contrato en Supabase
	$(PY) scripts/sembrar_db.py

web: ## Levanta la web en http://localhost:3000
	cd web && npm run dev
