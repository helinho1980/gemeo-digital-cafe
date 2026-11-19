"""Módulo de estresse térmico na florada (Physics-Informed).

ISC  = soma, na janela set-nov, de max(0, Tmax - T_crit)           [°C·dia]
K    = 1 / (1 + exp(alpha*(ISC - ISC50) - beta*irrigado))          [0..1]

ATENÇÃO: T_crit=34 °C, ISC50, alpha e beta são HIPÓTESES INICIAIS vindas do
rascunho de pesquisa. Devem ser calibrados com colheitas reais (tabela
colheitas_reais) e com literatura revisada. Ver docs/03_modelo_matematico.md.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from gemeo_cafe.config import JANELA_FLORADA_MESES, TEMP_CRITICA_FLORADA_C


def calcular_isc_historico(
    df_clima: pd.DataFrame, temp_critica: float = TEMP_CRITICA_FLORADA_C
) -> pd.DataFrame:
    """ISC por ano a partir de clima diário (índice = data; col. temp_max_c)."""
    df = df_clima.copy()
    df.index = pd.to_datetime(df.index)
    flor = df[df.index.month.isin(JANELA_FLORADA_MESES)].copy()
    flor["excesso_termico"] = np.maximum(0.0, flor["temp_max_c"] - temp_critica)

    return flor.groupby(flor.index.year).agg(
        isc_acumulado=("excesso_termico", "sum"),
        dias_acima_limiar=("excesso_termico", lambda x: int((x > 0).sum())),
        temp_max_absoluta=("temp_max_c", "max"),
        chuva_florada_mm=("precipitacao_mm", "sum"),
    )


def calcular_k_florada(
    isc,
    irrigado: bool = False,
    isc_50: float = 25.0,
    alpha: float = 0.15,
    beta: float = 1.8,
):
    """Retenção produtiva (0..1). Aceita escalar ou array numpy (vetorizado)."""
    expoente = alpha * (np.asarray(isc, dtype=float) - isc_50) - beta * float(irrigado)
    k = 1.0 / (1.0 + np.exp(expoente))
    return float(k) if np.ndim(k) == 0 else k
