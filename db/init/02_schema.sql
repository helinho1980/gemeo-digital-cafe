-- Esquema base do Gêmeo Digital Bio-Econômico (v1)
-- Unidade básica de simulação: o talhão.

CREATE TABLE IF NOT EXISTS propriedades (
    id            SERIAL PRIMARY KEY,
    nome          VARCHAR(150) NOT NULL,
    municipio     VARCHAR(100) DEFAULT 'Garça',
    estado        CHAR(2)      DEFAULT 'SP',
    localizacao   GEOMETRY(Point, 4326),          -- sede (lat/lon)
    criado_em     TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS talhoes (
    id                   SERIAL PRIMARY KEY,
    propriedade_id       INT REFERENCES propriedades(id) ON DELETE CASCADE,
    nome                 VARCHAR(100) NOT NULL,
    cultivar             VARCHAR(80),             -- Catuaí, Obatã, Arara...
    porta_enxerto        VARCHAR(80),             -- ex.: Apoatã
    ano_plantio          INT,
    espacamento_linha_m  NUMERIC(4,2),
    espacamento_planta_m NUMERIC(4,2),
    irrigado             BOOLEAN DEFAULT FALSE,
    area_hectares        NUMERIC(10,2),
    geometria            GEOMETRY(Polygon, 4326)  -- contorno exato
);

CREATE TABLE IF NOT EXISTS clima_diario (
    data                  DATE NOT NULL,
    propriedade_id        INT REFERENCES propriedades(id) ON DELETE CASCADE,
    temp_max_c            NUMERIC(5,2),
    temp_min_c            NUMERIC(5,2),
    precipitacao_mm       NUMERIC(6,2),
    radiacao_solar_mj     NUMERIC(6,2),
    umidade_relativa_pct  NUMERIC(5,2),
    fonte                 VARCHAR(30) DEFAULT 'NASA_POWER',
    PRIMARY KEY (data, propriedade_id)
);

CREATE TABLE IF NOT EXISTS monitoramento_satelite (
    data_imagem          DATE NOT NULL,
    talhao_id            INT REFERENCES talhoes(id) ON DELETE CASCADE,
    ndvi_medio           NUMERIC(5,4),            -- vigor vegetativo
    ndwi_medio           NUMERIC(5,4),            -- água foliar
    cobertura_nuvens_pct NUMERIC(5,2),
    PRIMARY KEY (data_imagem, talhao_id)
);

CREATE TABLE IF NOT EXISTS mercado_financeiro (
    data                    DATE PRIMARY KEY,
    cafe_ice_cents_lb       NUMERIC(8,2),         -- KC=F em centavos de dólar/lb
    dolar_brl               NUMERIC(8,4),
    cafe_saca_brl_paridade  NUMERIC(10,2),        -- paridade teórica R$/saca 60 kg
    indice_fertilizante_npk NUMERIC(10,2)         -- p/ relação de troca (barter)
);

CREATE TABLE IF NOT EXISTS colheitas_reais (
    -- Dado de campo dos produtores parceiros: base de calibração (α, β, ISC50...)
    id                    SERIAL PRIMARY KEY,
    talhao_id             INT REFERENCES talhoes(id) ON DELETE CASCADE,
    safra                 VARCHAR(9) NOT NULL,    -- ex.: '2026/27'
    produtividade_sc_ha   NUMERIC(6,2),
    observacoes           TEXT,
    UNIQUE (talhao_id, safra)
);

CREATE TABLE IF NOT EXISTS simulacoes_cenarios (
    id                            SERIAL PRIMARY KEY,
    talhao_id                     INT REFERENCES talhoes(id),
    data_simulacao                TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    nome_cenario                  VARCHAR(150),
    parametros_entrada            JSONB,          -- {"reducao_adubo_pct": 15, ...}
    produtividade_estimada_sc_ha  NUMERIC(6,2),
    custo_estimado_brl_ha         NUMERIC(10,2),
    margem_liquida_brl_ha         NUMERIC(10,2)
);

CREATE INDEX IF NOT EXISTS idx_talhoes_geometria ON talhoes USING GIST (geometria);
CREATE INDEX IF NOT EXISTS idx_clima_data        ON clima_diario (data DESC);
