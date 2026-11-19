# Gêmeo Digital Bio-Econômico para a Cafeicultura

Plataforma de apoio à decisão que cria uma réplica virtual de cada **talhão** de café,
cruzando **clima + satélite + mercado** para responder perguntas do tipo
*"e se eu reduzir a adubação em 20% com o dólar nesse patamar?"* — em linguagem do produtor
(sacas/ha, custo por saca, margem líquida, risco de prejuízo).

- **Recorte piloto:** Polo cafeeiro de Garça / Bauru – SP (Indicação Geográfica)
- **Horizonte acadêmico:** Iniciação Científica → TCC → Doutorado Direto (2030)
- **Princípio:** começar 100% com dados remotos (sem sensores IoT) e dados que o produtor já tem.

## Estrutura

```
gemeo-digital-cafe/
├── docs/                 Documentação de pesquisa e engenharia (comece por 00 e 07)
│   └── caderno_pesquisa/ Perguntas de negócio do produtor -> hipóteses -> features
├── db/init/              SQL do PostgreSQL + PostGIS (roda sozinho no docker compose)
├── data/                 raw / interim / processed / external  (fora do git)
├── src/gemeo_cafe/
│   ├── config.py         Configuração central (.env)
│   ├── ingestao/         NASA POWER (clima), yfinance (mercado), Google Earth Engine (satélite)
│   ├── modelos/          Estresse térmico (ISC/K), Monte Carlo, [balanço hídrico/GDD - Sprint 2]
│   ├── bioeconomia/      Relação de troca (barter) e, depois, margem/hedge
│   ├── db/               Conexão com o banco
│   └── app/              Painel Streamlit (MVP para mostrar ao produtor)
├── scripts/              Passo a passo executável (01 → 04)
├── notebooks/            Análises exploratórias (Sprint 2)
├── tests/                Testes automatizados (pytest)
└── pesquisa/             Revisão bibliográfica, entrevistas, publicações, orientadores
```

## Primeiros passos

```bash
cp .env.example .env            # ajuste a senha do banco
make setup                      # cria .venv e instala dependências
source .venv/bin/activate
make test                       # 11 testes devem passar
PYTHONPATH=src python scripts/04_simulacao_exemplo.py   # simulação sem internet/banco

# com internet:
PYTHONPATH=src python scripts/01_ingestao_clima.py
PYTHONPATH=src python scripts/02_ingestao_mercado.py
PYTHONPATH=src python scripts/03_consolidar_base.py
make app                        # painel Streamlit

# banco (opcional nesta fase):
make db-up
```

> Dica: para não precisar de `PYTHONPATH=src`, rode `pip install -e .` depois de criar um
> `pyproject.toml` (pendência P-08 em `docs/07_pendencias_e_correcoes.md`).

## Estado atual (v0.1)

| Camada | Estado |
|---|---|
| Banco (schema PostGIS) | pronto, ainda não conectado ao pipeline |
| Ingestão clima / mercado | pronta (testar em campo com internet) |
| Ingestão satélite (GEE) | pronta, **não testada** (exige conta GEE) |
| Estresse térmico + Monte Carlo | pronto, testado, **parâmetros não calibrados** |
| Painel Streamlit | pronto |
| Balanço hídrico / graus-dia | pendente (Sprint 2) |
