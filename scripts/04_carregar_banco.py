"""Carrega clima e mercado (data/interim) no PostgreSQL. Requer `make db-up`."""
import pandas as pd

from gemeo_cafe.config import DATA_INTERIM
from gemeo_cafe.db.carga import carregar_tabela
from gemeo_cafe.db.conexao import get_engine


def main():
    engine = get_engine()
    for arquivo, tabela in [("clima_diario.csv", "clima_diario"), ("mercado_diario.csv", "mercado_diario")]:
        df = pd.read_csv(DATA_INTERIM / arquivo, index_col="data", parse_dates=True)
        print(f"{tabela}: {carregar_tabela(df, tabela, engine)} linhas")


if __name__ == "__main__":
    main()
