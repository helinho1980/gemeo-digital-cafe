"""Painel do produtor (MVP). Rodar:  streamlit run src/gemeo_cafe/app/app_streamlit.py"""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from gemeo_cafe.bioeconomia.relacao_troca import sacas_por_tonelada
from gemeo_cafe.config import DATA_PROCESSED
from gemeo_cafe.modelos.estresse_termico import calcular_isc_historico
from gemeo_cafe.modelos.monte_carlo import CENARIOS_CLIMA, ParametrosSafra, simular, simular_historico

st.set_page_config(page_title="Gêmeo Digital Café - Garça/Bauru", layout="wide")
st.title("☕ Gêmeo Digital Bio-Econômico | Cafeicultura")
st.caption("Microrregião: Polo de Garça / Bauru - SP · Modelo: estresse térmico + risco financeiro · "
           "**Protótipo: parâmetros ainda não calibrados com dados reais.**")

# ---------------- Barra lateral ----------------
st.sidebar.header("1. Perfil do Talhão")
nome_talhao = st.sidebar.text_input("Identificação do Talhão", "Talhão 01 - Catuaí / Apoatã")
sistema = st.sidebar.radio("Manejo Hídrico", ["Sequeiro", "Irrigado"])
prod_pot = st.sidebar.slider("Produtividade Potencial (sc/ha)", 15.0, 70.0, 40.0, 1.0)

st.sidebar.header("2. Cenário Climático & Mercado")
ARQ_RESUMO = DATA_PROCESSED / "resumo_safras.csv"
resumo_hist = pd.read_csv(ARQ_RESUMO, index_col="safra") if ARQ_RESUMO.exists() else None
RECORTES_ROTULOS = {"Todos os anos": "todos", "Anos quentes (ISC acima do P75)": "anos_quentes",
                    "Anos secos (ISNA abaixo do P25)": "anos_secos"}
if resumo_hist is not None:
    recorte = RECORTES_ROTULOS[st.sidebar.selectbox("Safras reais usadas na simulação", list(RECORTES_ROTULOS))]
else:
    cenario = st.sidebar.selectbox("Cenário Climático (Florada Set-Nov) - hipotético", list(CENARIOS_CLIMA))
    isc_medio, isc_desvio = CENARIOS_CLIMA[cenario]
preco = st.sidebar.slider("Preço Futuro Café (R$/saca 60kg)", 800.0, 2200.0, 1450.0, 25.0)
custo_fixo = st.sidebar.number_input("Custo Fixo / Tratos Culturais (R$/ha)", value=18000.0, step=500.0)
custo_colh = st.sidebar.number_input("Custo Variável Colheita/Benef. (R$/saca)", value=220.0, step=10.0)
custo_irr = 0.0
if sistema == "Irrigado":
    custo_irr = st.sidebar.number_input("Custo da irrigação (R$ por mm/ha)", value=0.0, step=1.0,
                                        help="Preencha com energia + água + mão de obra. Zero favorece o irrigado.")

params = ParametrosSafra(
    prod_potencial_sc_ha=prod_pot, irrigado=(sistema == "Irrigado"), preco_saca_brl=preco,
    custo_fixo_ha=custo_fixo, custo_colheita_por_saca=custo_colh, custo_irrigacao_brl_por_mm_ha=custo_irr,
)
if resumo_hist is not None:
    try:
        res = simular_historico(resumo_hist, params, recorte)
    except ValueError as erro:
        st.error(str(erro))
        st.stop()
    fonte_clima = f"{res.n_safras_base} safras reais"
else:
    params.isc_medio, params.isc_desvio = isc_medio, isc_desvio
    res = simular(params)
    fonte_clima = "cenário hipotético (rode o script 05 para usar o histórico real)"
r = res.resumo()

aba1, aba2, aba3, aba4 = st.tabs(["📊 Simulador Bio-Econômico", "🌡️ Histórico Climático Regional", "💱 Relação de Troca (Barter)", "💧 Balanço Hídrico por Safra"])

with aba1:
    st.subheader(f"Resultado: {nome_talhao} ({sistema})")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Produtividade Estimada", f"{r['produtividade_media_sc_ha']:.1f} sc/ha")
    c2.metric("Margem Líquida Média", f"R$ {r['margem_media_brl_ha']:,.0f}/ha")
    c3.metric("Pior Cenário (5%)", f"R$ {r['pior_cenario_5pct_brl_ha']:,.0f}/ha")
    c4.metric("Risco de Prejuízo", f"{r['probabilidade_prejuizo_pct']:.1f}%")
    fig = px.histogram(pd.DataFrame({"Margem Líquida (R$/ha)": res.margem_brl_ha}),
                       x="Margem Líquida (R$/ha)", nbins=50,
                       title=f"Distribuição de probabilidade do lucro por hectare ({params.n_simulacoes:,} cenários; clima: {fonte_clima})",
                       color_discrete_sequence=["#2E7D32"])
    fig.add_vline(x=0, line_dash="dash", line_color="red", annotation_text="Equilíbrio (R$ 0)")
    fig.add_vline(x=float(np.mean(res.margem_brl_ha)), line_color="orange", annotation_text="Média")
    st.plotly_chart(fig, width="stretch")

with aba2:
    st.subheader("Histórico de ondas de calor na florada")
    arq = DATA_PROCESSED / "base_cafe_bauru_garca.csv"
    if arq.exists():
        base = pd.read_csv(arq, index_col="data")
        st.dataframe(calcular_isc_historico(base), width="stretch")
    else:
        st.warning("Rode `make ingestao-clima` e `make ingestao-mercado` primeiro "
                   "(ou scripts/03_consolidar_base.py).")

with aba3:
    st.subheader("Calculadora rápida de relação de troca (insumo vs. saca)")
    adubo = st.number_input("Preço da tonelada de fertilizante NPK (R$)", value=3600.0, step=100.0)
    st.info(f"Com o café a **R$ {preco:,.2f}/saca**, são necessárias "
            f"**{sacas_por_tonelada(adubo, preco):.2f} sacas** por tonelada de fertilizante.")

with aba4:
    st.subheader("Histórico por safra: estresse térmico + déficit hídrico")
    arq_safras = DATA_PROCESSED / "resumo_safras.csv"
    if arq_safras.exists():
        safras = pd.read_csv(arq_safras, index_col="safra")
        safras = safras[safras["completa"]]
        col = "prod_rel_irr" if sistema == "Irrigado" else "prod_rel_seq"
        graf = pd.DataFrame({"Safra": safras.index.astype(str) + "/" + (safras.index + 1).astype(str).str[-2:],
                             "Produtividade estimada (sc/ha)": (safras[col] * prod_pot).round(1)})
        fig2 = px.bar(graf, x="Safra", y="Produtividade estimada (sc/ha)",
                      title=f"Produtividade estimada por safra ({sistema}, potencial {prod_pot:.0f} sc/ha)",
                      color_discrete_sequence=["#2E7D32"])
        st.plotly_chart(fig2, width="stretch")
        st.dataframe(safras[["isc_acumulado", "gd_set_jun", "chuva_set_mar_mm",
                             "deficit_seq_mm", "isna_seq", "k_termico_seq", "k_hidrico_seq",
                             "prod_rel_seq", "lamina_irrigacao_set_mar_mm", "prod_rel_irr"]],
                     width="stretch")
        st.caption("ISNA = ETr/ETc na janela set-mar. Kc, CAD e Ky são placeholders não calibrados.")
    else:
        st.warning("Rode `python scripts/05_balanco_hidrico.py` primeiro.")
