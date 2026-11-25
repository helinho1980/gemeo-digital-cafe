"""Carga das bases no banco (substitui o conteúdo da tabela)."""
from __future__ import annotations

import pandas as pd
from sqlalchemy import inspect, text


def carregar_tabela(df: pd.DataFrame, tabela: str, engine) -> int:
    """Apaga o conteúdo da tabela e insere df (índice 'data' vira coluna)."""
    dados = df.reset_index()
    with engine.begin() as conn:
        if inspect(conn).has_table(tabela):
            conn.execute(text(f"DELETE FROM {tabela}"))
        dados.to_sql(tabela, conn, if_exists="append", index=False)
    return len(dados)
