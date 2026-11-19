"""Painel do produtor (MVP). Rodar:  streamlit run src/gemeo_cafe/app/app_streamlit.py"""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from gemeo_cafe.bioeconomia.relacao_troca import sacas_por_tonelada
from gemeo_cafe.config import DATA_PROCESSED
from gemeo_cafe.modelos.estresse_termico import calcular_isc_historico
from gemeo_cafe.modelos.monte_carlo import CENARIOS_CLIMA, ParametrosSafra, simular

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
cenario = st.sidebar.selectbox("Cenário Climático (Florada Set-Nov)", list(CENARIOS_CLIMA))
isc_medio, isc_desvio = CENARIOS_CLIMA[cenario]
preco = st.sidebar.slider("Preço Futuro Café (R$/saca 60kg)", 800.0, 2200.0, 1450.0, 25.0)
custo_fixo = st.sidebar.number_input("Custo Fixo / Tratos Culturais (R$/ha)", value=18000.0, step=500.0)
custo_colh = st.sidebar.number_input("Custo Variável Colheita/Benef. (R$/saca)", value=220.0, step=10.0)

res = simular(ParametrosSafra(
    prod_potencial_sc_ha=prod_pot, irrigado=(sistema == "Irrigado"),
    isc_medio=isc_medio, isc_desvio=isc_desvio, preco_saca_brl=preco,
    custo_fixo_ha=custo_fixo, custo_colheita_por_saca=custo_colh,
))
r = res.resumo()

aba1, aba2, aba3 = st.tabs(["📊 Simulador Bio-Econômico", "🌡️ Histórico Climático Regional", "💱 Relação de Troca (Barter)"])

with aba1:
    st.subheader(f"Resultado: {nome_talhao} ({sistema})")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Produtividade Estimada", f"{r['produtividade_media_sc_ha']:.1f} sc/ha")
    c2.metric("Margem Líquida Média", f"R$ {r['margem_media_brl_ha']:,.0f}/ha")
    c3.metric("Pior Cenário (5%)", f"R$ {r['pior_cenario_5pct_brl_ha']:,.0f}/ha")
    c4.metric("Risco de Prejuízo", f"{r['probabilidade_prejuizo_pct']:.1f}%")
    fig = px.histogram(pd.DataFrame({"Margem Líquida (R$/ha)": res.margem_brl_ha}),
                       x="Margem Líquida (R$/ha)", nbins=50,
                       title="Distribuição de probabilidade do lucro por hectare (5.000 cenários)",
                       color_discrete_sequence=["#2E7D32"])
    fig.add_vline(x=0, line_dash="dash", line_color="red", annotation_text="Equilíbrio (R$ 0)")
    fig.add_vline(x=float(np.mean(res.margem_brl_ha)), line_color="orange", annotation_text="Média")
    st.plotly_chart(fig, use_container_width=True)

with aba2:
    st.subheader("Histórico de ondas de calor na florada")
    arq = DATA_PROCESSED / "base_cafe_bauru_garca.csv"
    if arq.exists():
        base = pd.read_csv(arq, index_col="data")
        st.dataframe(calcular_isc_historico(base), use_container_width=True)
    else:
        st.warning("Rode `make ingestao-clima` e `make ingestao-mercado` primeiro "
                   "(ou scripts/03_consolidar_base.py).")

with aba3:
    st.subheader("Calculadora rápida de relação de troca (insumo vs. saca)")
    adubo = st.number_input("Preço da tonelada de fertilizante NPK (R$)", value=3600.0, step=100.0)
    st.info(f"Com o café a **R$ {preco:,.2f}/saca**, são necessárias "
            f"**{sacas_por_tonelada(adubo, preco):.2f} sacas** por tonelada de fertilizante.")
