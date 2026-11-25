-- Executa automaticamente na primeira criação do volume (docker compose up).
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS clima_diario (
    data                  DATE PRIMARY KEY,
    temp_max_c            DOUBLE PRECISION,
    temp_min_c            DOUBLE PRECISION,
    precipitacao_mm       DOUBLE PRECISION,
    radiacao_solar_mj     DOUBLE PRECISION,
    umidade_relativa_pct  DOUBLE PRECISION
);

CREATE TABLE IF NOT EXISTS mercado_diario (
    data                    DATE PRIMARY KEY,
    cafe_cents_lb           DOUBLE PRECISION,
    dolar_brl               DOUBLE PRECISION,
    cafe_saca_brl_paridade  DOUBLE PRECISION
);

CREATE TABLE IF NOT EXISTS talhoes (
    id        SERIAL PRIMARY KEY,
    nome      TEXT NOT NULL,
    cultivar  TEXT,
    irrigado  BOOLEAN DEFAULT FALSE,
    geom      geometry(Polygon, 4326)
);

-- Colheitas reais: base para calibrar o modelo (ainda vazia).
CREATE TABLE IF NOT EXISTS colheitas_reais (
    id                 SERIAL PRIMARY KEY,
    talhao_id          INTEGER REFERENCES talhoes(id),
    safra              INTEGER NOT NULL,
    produtividade_sc_ha DOUBLE PRECISION NOT NULL,
    fonte              TEXT
);
