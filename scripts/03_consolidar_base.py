"""Cruza clima + mercado por data -> data/processed/base_cafe_bauru_garca.csv"""
import pandas as pd

from gemeo_cafe.config import DATA_PROCESSED, DATA_RAW

if __name__ == "__main__":
    clima = pd.read_csv(DATA_RAW / "clima_nasa_power.csv", index_col="data", parse_dates=True)
    mercado = pd.read_csv(DATA_RAW / "mercado.csv", index_col="data", parse_dates=True)
    base = clima.join(mercado, how="inner")
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    base.to_csv(DATA_PROCESSED / "base_cafe_bauru_garca.csv")
    print(base.tail(10))
