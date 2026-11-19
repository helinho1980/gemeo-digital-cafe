"""Baixa clima diário (NASA POWER) e salva em data/raw/clima_nasa_power.csv"""
from datetime import date

from gemeo_cafe.config import DATA_RAW, LATITUDE, LONGITUDE
from gemeo_cafe.ingestao.clima_nasa_power import buscar_clima

if __name__ == "__main__":
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    df = buscar_clima(LATITUDE, LONGITUDE, "2013-01-01", date.today().isoformat())
    df.to_csv(DATA_RAW / "clima_nasa_power.csv")
    print(f"{len(df)} dias salvos em data/raw/clima_nasa_power.csv")
