"""Ingestão de mercado: café arábica (ICE, KC=F) e dólar (USDBRL=X)."""
from __future__ import annotations

import pandas as pd
import yfinance as yf

from gemeo_cafe.config import LIBRAS_POR_SACA


def paridade_saca_brl(cents_lb: pd.Series | float, dolar_brl: pd.Series | float):
    """Converte centavos de dólar/lb em R$/saca de 60 kg (paridade teórica NY)."""
    return (cents_lb / 100.0) * LIBRAS_POR_SACA * dolar_brl


def _fechamento(ticker: str, inicio: str, fim: str) -> pd.Series:
    df = yf.download(ticker, start=inicio, end=fim, progress=False, auto_adjust=False)
    close = df["Close"]
    if isinstance(close, pd.DataFrame):  # yfinance recente devolve colunas MultiIndex
        close = close.squeeze(axis=1)
    return close


def buscar_mercado(inicio: str, fim: str) -> pd.DataFrame:
    cafe = _fechamento("KC=F", inicio, fim)
    dolar = _fechamento("USDBRL=X", inicio, fim)
    df = pd.DataFrame({"cafe_cents_lb": cafe, "dolar_brl": dolar}).dropna()
    df.index.name = "data"
    df["cafe_saca_brl_paridade"] = paridade_saca_brl(
        df["cafe_cents_lb"], df["dolar_brl"]
    ).round(2)
    return df
