"""Baixa clima diário (NASA POWER) -> data/interim/clima_diario.csv"""
import argparse
from datetime import date, timedelta

from gemeo_cafe.config import DATA_INTERIM, LATITUDE, LONGITUDE
from gemeo_cafe.ingestao.clima_nasa_power import buscar_clima


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inicio", default="2010-01-01")
    ap.add_argument("--fim", default=str(date.today() - timedelta(days=3)))  # NASA tem defasagem
    a = ap.parse_args()

    df = buscar_clima(LATITUDE, LONGITUDE, a.inicio, a.fim)
    DATA_INTERIM.mkdir(parents=True, exist_ok=True)
    destino = DATA_INTERIM / "clima_diario.csv"
    df.to_csv(destino)
    print(f"{len(df)} dias salvos em {destino}")


if __name__ == "__main__":
    main()
