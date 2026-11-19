.PHONY: setup db-up db-down ingestao-clima ingestao-mercado app test

setup:
	python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

db-up:
	docker compose up -d

db-down:
	docker compose down

ingestao-clima:
	python scripts/01_ingestao_clima.py

ingestao-mercado:
	python scripts/02_ingestao_mercado.py

app:
	streamlit run src/gemeo_cafe/app/app_streamlit.py

test:
	python -m pytest -q
