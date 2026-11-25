"""Une clima diário + mercado em uma única base (data/processed)."""
from __future__ import annotations

import pandas as pd

LIMITE_FFILL_DIAS = 5  # mercado não opera em fins de semana/feriados


def consolidar_base(
    clima: pd.DataFrame, mercado: pd.DataFrame, cepea: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Clima é a espinha dorsal (todos os dias); mercado e CEPEA são propagados até 5 dias."""
    c = clima.copy()
    m = mercado.copy()
    c.index = pd.to_datetime(c.index)
    m.index = pd.to_datetime(m.index)
    if cepea is not None:
        ce = cepea.copy()
        ce.index = pd.to_datetime(ce.index)
        m = m.join(ce, how="outer")
    base = c.join(m, how="left")
    colunas_mercado = [col for col in m.columns if col in base.columns]
    base[colunas_mercado] = base[colunas_mercado].ffill(limit=LIMITE_FFILL_DIAS)
    base.index.name = "data"
    return base.sort_index()
