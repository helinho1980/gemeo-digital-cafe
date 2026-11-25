"""Resumo por safra: clima -> estresse térmico + balanço hídrico -> produtividade relativa.

Safra Y = ano fenológico que começa em setembro de Y (florada) e colhe em abr-jun de Y+1.
produtividade relativa = K_termico * K_hidrico  (fração da produtividade potencial).
Hipótese multiplicativa e parâmetros ainda NÃO calibrados.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from gemeo_cafe.config import LATITUDE, TEMP_CRITICA_FLORADA_C
from gemeo_cafe.modelos.balanco_hidrico import (
    JANELA_HIDRICA_MESES,
    balanco_hidrico_diario,
    calcular_k_hidrico,
    graus_dia_acumulados,
)
from gemeo_cafe.modelos.estresse_termico import calcular_isc_historico, calcular_k_florada


def ano_safra(indice: pd.DatetimeIndex) -> np.ndarray:
    """Safra a que cada data pertence (set-ago): ano da data se mês >= 9, senão ano-1."""
    return np.where(indice.month >= 9, indice.year, indice.year - 1)


def normalizar_parametros_termicos(isc: pd.Series) -> dict:
    """Calibração PROVISÓRIA pela distribuição histórica do ISC (não é calibração real).

    Ano mediano mantém ~90% da produtividade (K=0,9) e o ano no percentil 90 perde 50%
    (K=0,5): isc_50 = P90 e alpha = ln(9)/(P90-P50). Serve para o modelo discriminar
    anos quentes de anos amenos enquanto não há colheitas reais para calibrar.
    """
    p50, p90 = float(isc.quantile(0.5)), float(isc.quantile(0.9))
    if p90 <= p50:
        raise ValueError("ISC sem variação suficiente para normalizar")
    return {"isc_50": p90, "alpha": float(np.log(9.0) / (p90 - p50))}


def resumo_por_safra(
    clima: pd.DataFrame,
    latitude: float = LATITUDE,
    ky: float = 1.0,
    temp_critica: float | None = None,
    isc_50: float = 25.0,
    alpha: float = 0.15,
    beta: float = 1.8,
    normalizar_isc: bool = False,
    **kw_balanco,
) -> pd.DataFrame:
    seq = balanco_hidrico_diario(clima, latitude, irrigado=False, **kw_balanco)
    irr = balanco_hidrico_diario(clima, latitude, irrigado=True, **kw_balanco)
    c = clima.dropna(subset=["temp_max_c", "temp_min_c"]).copy()
    c.index = pd.to_datetime(c.index)
    gd = graus_dia_acumulados(c)

    tcrit = TEMP_CRITICA_FLORADA_C if temp_critica is None else temp_critica
    isc = calcular_isc_historico(clima.dropna(subset=["temp_max_c"]), tcrit)
    isc.index.name = "safra"
    if normalizar_isc:
        isc_50, alpha = (normalizar_parametros_termicos(isc["isc_acumulado"])[k] for k in ("isc_50", "alpha"))

    def na_janela(df):
        return df[df.index.month.isin(JANELA_HIDRICA_MESES)]

    s_seq, s_irr = na_janela(seq), na_janela(irr)
    safra_seq = ano_safra(s_seq.index)
    g = pd.DataFrame({
        "chuva_set_mar_mm": s_seq.groupby(safra_seq)["chuva_mm"].sum(),
        "etc_set_mar_mm": s_seq.groupby(safra_seq)["etc_mm"].sum(),
        "etr_seq_mm": s_seq.groupby(safra_seq)["etr_mm"].sum(),
        "lamina_irrigacao_set_mar_mm": s_irr.groupby(ano_safra(s_irr.index))["irrigacao_mm"].sum(),
        "dias_com_dados_set_mar": s_seq.groupby(safra_seq).size(),
    })
    g.index.name = "safra"
    g["deficit_seq_mm"] = g["etc_set_mar_mm"] - g["etr_seq_mm"]
    g["isna_seq"] = (g["etr_seq_mm"] / g["etc_set_mar_mm"]).clip(0, 1)

    # graus-dia acumulados de 1º set (Y) a 30 jun (Y+1); NÃO é a soma florada→maturação da literatura
    em_ciclo = gd[gd.index.month.isin([9, 10, 11, 12, 1, 2, 3, 4, 5, 6])]
    g["gd_set_jun"] = em_ciclo.groupby(ano_safra(em_ciclo.index)).sum()

    out = isc.join(g, how="inner")
    esperado = 30 + 31 + 30 + 31 + 31 + 28 + 31  # set-mar (fev=28; ano bissexto tolerado)
    out["cobertura_set_mar_pct"] = (out["dias_com_dados_set_mar"] / esperado * 100).clip(upper=100).round(1)
    out["completa"] = out["cobertura_set_mar_pct"] >= 95.0

    kt = dict(isc_50=isc_50, alpha=alpha, beta=beta)
    out["k_termico_seq"] = calcular_k_florada(out["isc_acumulado"].to_numpy(), irrigado=False, **kt)
    out["k_termico_irr"] = calcular_k_florada(out["isc_acumulado"].to_numpy(), irrigado=True, **kt)
    out["k_hidrico_seq"] = calcular_k_hidrico(out["isna_seq"].to_numpy(), ky)
    out["prod_rel_seq"] = out["k_termico_seq"] * out["k_hidrico_seq"]
    out["prod_rel_irr"] = out["k_termico_irr"] * 1.0  # irrigado: ISNA = 1 por construção
    out = out.drop(columns=["dias_com_dados_set_mar"]).round(4)
    out.attrs["parametros"] = {"temp_critica_c": tcrit, "isc_50": isc_50, "alpha": alpha, "beta": beta,
                               "ky": ky, "normalizar_isc": normalizar_isc}
    return out
