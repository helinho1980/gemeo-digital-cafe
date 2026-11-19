"""Ingestão de clima diário via NASA POWER (comunidade AG)."""
from __future__ import annotations

import pandas as pd
import requests

URL_NASA_POWER = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMETROS = "T2M_MAX,T2M_MIN,PRECTOTCORR,ALLSKY_SFC_SW_DWN,RH2M"

RENOMEAR = {
    "T2M_MAX": "temp_max_c",
    "T2M_MIN": "temp_min_c",
    "PRECTOTCORR": "precipitacao_mm",
    "ALLSKY_SFC_SW_DWN": "radiacao_solar_mj",
    "RH2M": "umidade_relativa_pct",
}


def buscar_clima(lat: float, lon: float, inicio: str, fim: str) -> pd.DataFrame:
    """Datas no formato 'YYYY-MM-DD'. Retorna DataFrame indexado por 'data'."""
    params = {
        "parameters": PARAMETROS,
        "community": "AG",
        "longitude": lon,
        "latitude": lat,
        "start": inicio.replace("-", ""),
        "end": fim.replace("-", ""),
        "format": "JSON",
    }
    r = requests.get(URL_NASA_POWER, params=params, timeout=60)
    r.raise_for_status()
    dados = r.json()["properties"]["parameter"]
    return normalizar_clima(pd.DataFrame(dados))


def normalizar_clima(df: pd.DataFrame) -> pd.DataFrame:
    """Padroniza nomes/índice e remove o valor-sentinela -999 da NASA."""
    df = df.copy()
    df.index = pd.to_datetime(df.index, format="%Y%m%d")
    df.index.name = "data"
    df = df.rename(columns=RENOMEAR)
    df = df.where(df > -900)  # -999 = dado ausente
    return df.dropna(subset=["temp_max_c"])
