# Gêmeo Digital bio-econômico do café (Garça/SP)

Projeto de doutorado direto. Cadeia: clima → balanço hídrico → produtividade → resultado econômico.

## Estrutura
- `src/gemeo_cafe/` — código reutilizável (ingestão, modelos, bioeconomia, db, app)
- `scripts/` — passos da pipeline de dados (01 clima, 02 mercado, 03 consolidar, 04 banco, 05 balanço hídrico)
- `db/init/` — SQL executado na criação do PostgreSQL/PostGIS
- `notebooks/` — análises exploratórias
- `data/raw/` — dados brutos (ex.: `preco_cepea.csv`); `interim/` e `processed/` não são versionados
- `tests/` — testes automatizados

## Primeira execução (Windows/PowerShell)

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    pip install -e .
    copy .env.example .env          # edite a senha do banco
    python -m pytest -q             # deve passar tudo

    python scripts/01_ingestao_clima.py
    python scripts/02_ingestao_mercado.py
    python scripts/03_consolidar_base.py
    python scripts/05_balanco_hidrico.py --normalizar-isc
    streamlit run src/gemeo_cafe/app/app_streamlit.py

Painel visual + API: `uvicorn gemeo_cafe.api.main:app --reload` e abra http://127.0.0.1:8000 (Swagger técnico em /docs)

Banco (opcional, requer Docker): `docker compose up -d` e depois `python scripts/04_carregar_banco.py`.
No Linux/macOS os mesmos passos existem como `make setup`, `make base`, `make app`, `make test`.

`data/raw/preco_cepea.csv` hoje contém 5 linhas FICTÍCIAS (fonte=EXEMPLO_SINTETICO) só para a pipeline rodar. Substitua pela série real do CEPEA/ESALQ (arábica, R$/saca 60 kg): aceita o CSV `data,preco_saca_brl,fonte` ou a planilha baixada do site (colunas `Data` e `À vista R$`).

Os parâmetros biológicos e econômicos são placeholders não calibrados.
