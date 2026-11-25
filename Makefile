.PHONY: setup db-up db-down ingestao-clima ingestao-mercado base balanco banco app api test

setup:
	python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && pip install -e .

db-up:
	docker compose up -d

db-down:
	docker compose down

ingestao-clima:
	python scripts/01_ingestao_clima.py

ingestao-mercado:
	python scripts/02_ingestao_mercado.py

base: ingestao-clima ingestao-mercado
	python scripts/03_consolidar_base.py

balanco:
	python scripts/05_balanco_hidrico.py

banco:
	python scripts/04_carregar_banco.py

app:
	streamlit run src/gemeo_cafe/app/app_streamlit.py

api:
	uvicorn gemeo_cafe.api.main:app --reload

test:
	python -m pytest -q
