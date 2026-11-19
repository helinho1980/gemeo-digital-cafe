# Modelo matemático (v0.1 — hipóteses a calibrar)

Na cafeicultura (*Coffea arabica*), a safra seguinte é decidida em grande parte entre setembro
e novembro (florada e pegamento de chumbinho). Calor excessivo nessa janela pode abortar flores.

## 1. Índice de Severidade de Calor na Florada
```
ISC = Σ (t = 01/set … 30/nov)  max(0, Tmax_t − T_crit)        T_crit = 34 °C
```
Ex.: 4 dias a 37 °C → (37−34)×4 = 12 °C·dia. Implementado em `calcular_isc_historico`.

## 2. Retenção produtiva
```
K = 1 / (1 + exp( α·(ISC − ISC50) − β·Irrigado ))              0 ≤ K ≤ 1
```
Defaults: ISC50 = 25, α = 0.15, β = 1.8. Em ISC = ISC50 (sequeiro) → K = 0,5.
`Irrigado` pode virar um índice contínuo (ex.: NDWI) no futuro.

## 3. Acoplamento bio-econômico
```
P_est = P_pot · K · f(F_adubo)
ML    = P_est · Preço_futuro − (Custo_fixo + Custo_adubo + Custo_colheita(P_est))
```
`f(F_adubo)` **ainda não está implementado** (hoje assume 1). Precisa de função de resposta
à adubação vinda de literatura/experimentos.

## 4. Monte Carlo
5.000 cenários: ISC ~ Normal(μ, σ) truncada em 0; preço ~ LogNormal(ln P0, σ_p).
Saídas: produtividade média, margem média, percentil 5% (VaR 95%), percentil 95%, P(prejuízo).

## Limitações conhecidas (tratar na tese)
1. T_crit = 34 °C e todos os parâmetros são **hipóteses**, não resultados.
2. ISC e preço são sorteados **independentes**; clima e preço podem se correlacionar.
3. Cenários "El Niño moderado/forte" (μ, σ do ISC) são **valores ilustrativos**.
4. Custos (R$ 18.000/ha fixo, R$ 220/saca) são **placeholders**; usar CONAB e dados de produtores.
5. Não há efeito de bienalidade, geada, déficit hídrico na granação, nem sombreamento.
6. Um único ponto climático (NASA POWER, grade grosseira) para toda a região; o ideal é por talhão.
7. Preço é paridade teórica NY; falta o *basis* local (CEPEA/ESALQ).
