"""Baixa café (KC=F) e dólar (USDBRL=X) e salva em data/raw/mercado.csv"""
from datetime import date

from gemeo_cafe.config import DATA_RAW
from gemeo_cafe.ingestao.mercado import buscar_mercado

if __name__ == "__main__":
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    df = buscar_mercado("2013-01-01", date.today().isoformat())
    df.to_csv(DATA_RAW / "mercado.csv")
    print(f"{len(df)} pregões salvos em data/raw/mercado.csv")
