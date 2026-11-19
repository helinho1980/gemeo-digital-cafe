# Arquitetura

Três camadas conectadas, na ordem em que serão construídas:

| Camada | Papel | Módulo |
|---|---|---|
| **Olhos** (campo) | NDVI/NDWI Sentinel-2 por talhão; clima diário NASA POWER | `ingestao/satelite_gee.py`, `ingestao/clima_nasa_power.py` |
| **Bolso** (mercado) | Café ICE (KC=F), dólar, insumos → R$/saca e barter | `ingestao/mercado.py`, `bioeconomia/` |
| **Cérebro** (modelo) | ISC → K_florada → produtividade → margem; Monte Carlo | `modelos/` |
| **Interface** | Painel em linguagem do produtor | `app/app_streamlit.py` |

## Dados
`data/raw` (como veio) → `data/interim` (limpo) → `data/processed` (pronto p/ modelo).
Banco: PostgreSQL + PostGIS (polígonos dos talhões, séries de clima/satélite/mercado,
colheitas reais para calibração, simulações salvas). TimescaleDB fica como evolução futura.

## Decisões de arquitetura
1. **Sem IoT no início**: satélite + API de clima + planilhas do produtor.
2. **Talhão é a unidade de simulação.**
3. **Modelo híbrido (physics-informed)**: equações agronômicas guiam o ML, em vez de caixa-preta.
4. **Streamlit primeiro**, React/FastAPI só depois de validar com produtores.
5. **Núcleo testável sem internet nem banco** (`modelos/` é puro numpy/pandas).
