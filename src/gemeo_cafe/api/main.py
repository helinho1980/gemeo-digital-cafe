"""API do Gêmeo Digital do café (FastAPI).

Rodar:  uvicorn gemeo_cafe.api.main:app --reload
Painel visual: http://127.0.0.1:8000  |  Docs técnicas (Swagger): http://127.0.0.1:8000/docs
"""
from __future__ import annotations

from typing import Literal

import numpy as np
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path

from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel, Field

from gemeo_cafe import config
from gemeo_cafe.api import dados
from gemeo_cafe.bioeconomia.relacao_troca import sacas_por_tonelada
from gemeo_cafe.modelos.monte_carlo import ParametrosSafra, selecionar_safras, simular_historico

AVISOS = [
    "Protótipo: Kc, CAD, Ky e os parâmetros térmicos ainda não foram calibrados com colheitas reais.",
    "A normalização do ISC é provisória (ano mediano K=0,9; ano P90 K=0,5).",
    "Clima e preço são sorteados de forma independente; custos são valores informados por você.",
]

app = FastAPI(
    title="Gêmeo Digital Bio-econômico do Café (Garça/SP)",
    version="0.2.0",
    description="Clima -> balanço hídrico -> produtividade relativa -> margem econômica. "
                "Dados: NASA POWER, Yahoo Finance (KC=F, câmbio) e CEPEA/ESALQ.",
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

Sistema = Literal["sequeiro", "irrigado"]


PAINEL = Path(__file__).parent / "static" / "painel.html"


@app.get("/", include_in_schema=False)
def raiz():
    return RedirectResponse("/painel")


@app.get("/painel", include_in_schema=False)
def painel():
    return FileResponse(PAINEL, media_type="text/html")


@app.get("/saude", summary="Estado do serviço e dos dados")
def saude():
    arquivos = ["resumo_safras.csv", "balanco_hidrico_seq.csv", "balanco_hidrico_irr.csv",
                "parametros_modelo.json", "base_cafe_bauru_garca.csv"]
    return {"status": "ok", "latitude": config.LATITUDE, "longitude": config.LONGITUDE,
            "arquivos": {a: (config.DATA_PROCESSED / a).exists() for a in arquivos}}


@app.get("/parametros", summary="Parâmetros do modelo em uso")
def parametros():
    return {"parametros": dados.parametros_modelo(), "avisos": AVISOS}


@app.get("/safras", summary="Indicadores e produtividade estimada por safra")
def safras(
    sistema: Sistema = "sequeiro",
    potencial_sc_ha: float = Query(40.0, gt=0, le=200),
    apenas_completas: bool = True,
):
    r = dados.resumo_safras()
    if apenas_completas:
        r = r[r["completa"].astype(bool)]
    col = "prod_rel_irr" if sistema == "irrigado" else "prod_rel_seq"
    itens = []
    for safra, linha in r.iterrows():
        d = {k: (None if v != v else v) for k, v in linha.to_dict().items()}
        d["completa"] = bool(d["completa"])
        d["safra"] = int(safra)
        d["rotulo"] = f"{int(safra)}/{str(int(safra) + 1)[-2:]}"
        d["produtividade_relativa"] = d[col]
        d["produtividade_estimada_sc_ha"] = round(float(linha[col]) * potencial_sc_ha, 2)
        itens.append(d)
    return {"sistema": sistema, "potencial_sc_ha": potencial_sc_ha, "n": len(itens),
            "safras": itens, "avisos": AVISOS}


@app.get("/safras/{safra}/diario", summary="Série diária do balanço hídrico (set Y a ago Y+1)")
def diario(safra: int, sistema: Sistema = "sequeiro"):
    b = dados.balanco(sistema)
    jan = b.loc[f"{safra}-09-01":f"{safra + 1}-08-31"]
    if jan.empty:
        raise HTTPException(status_code=404, detail=f"Sem dados para a safra {safra}/{safra + 1}.")
    cols = ["chuva_mm", "et0_mm", "etc_mm", "etr_mm", "arm_mm", "irrigacao_mm"]
    return {"safra": safra, "sistema": sistema, "dias": len(jan),
            "data": [d.strftime("%Y-%m-%d") for d in jan.index],
            **{c: [round(float(x), 2) for x in jan[c]] for c in cols}}


class SimulacaoEntrada(BaseModel):
    recorte: Literal["todos", "anos_quentes", "anos_secos"] = "todos"
    irrigado: bool = False
    prod_potencial_sc_ha: float = Field(40.0, gt=0, le=200)
    preco_saca_brl: float = Field(1450.0, gt=0)
    volatilidade_preco: float = Field(0.18, ge=0, le=2)
    custo_fixo_ha: float = Field(18000.0, ge=0)
    custo_colheita_por_saca: float = Field(220.0, ge=0)
    custo_irrigacao_brl_por_mm_ha: float = Field(0.0, ge=0, description="PREENCHER: custo por mm aplicado")
    n_simulacoes: int = Field(5000, ge=100, le=50000)
    semente: int = 42


@app.post("/simular", summary="Monte Carlo reamostrando safras reais + preço")
def simular_endpoint(e: SimulacaoEntrada):
    resumo = dados.resumo_safras()
    p = ParametrosSafra(
        prod_potencial_sc_ha=e.prod_potencial_sc_ha, irrigado=e.irrigado,
        preco_saca_brl=e.preco_saca_brl, volatilidade_preco=e.volatilidade_preco,
        custo_fixo_ha=e.custo_fixo_ha, custo_colheita_por_saca=e.custo_colheita_por_saca,
        custo_irrigacao_brl_por_mm_ha=e.custo_irrigacao_brl_por_mm_ha,
        n_simulacoes=e.n_simulacoes, semente=e.semente,
    )
    try:
        base = selecionar_safras(resumo, e.recorte)
        res = simular_historico(resumo, p, e.recorte)
    except ValueError as erro:
        raise HTTPException(status_code=422, detail=str(erro))

    def pct(x):
        v = np.percentile(x, [5, 25, 50, 75, 95])
        return {f"p{q}": round(float(a), 2) for q, a in zip([5, 25, 50, 75, 95], v)}

    return {
        "entrada": e.model_dump(),
        "base_historica": {"n_safras": int(len(base)), "safras": [int(s) for s in base.index]},
        "resumo": res.resumo(),
        "percentis_margem_brl_ha": pct(res.margem_brl_ha),
        "percentis_produtividade_sc_ha": pct(res.produtividade_sc_ha),
        "lamina_irrigacao_media_mm": None if res.lamina_mm is None else round(float(res.lamina_mm.mean()), 1),
        "avisos": AVISOS,
    }


@app.get("/relacao-troca", summary="Sacas de café por tonelada de insumo")
def relacao_troca(preco_ton_brl: float = Query(..., gt=0), preco_saca_brl: float = Query(..., gt=0)):
    return {"sacas_por_tonelada": round(sacas_por_tonelada(preco_ton_brl, preco_saca_brl), 3)}
