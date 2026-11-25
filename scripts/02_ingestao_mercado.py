"""Baixa café arábica (KC=F) e dólar -> data/interim/mercado_diario.csv"""
import argparse
from datetime import date

from gemeo_cafe.config import DATA_INTERIM
from gemeo_cafe.ingestao.mercado import buscar_mercado


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inicio", default="2010-01-01")
    ap.add_argument("--fim", default=str(date.today()))
    a = ap.parse_args()

    df = buscar_mercado(a.inicio, a.fim)
    if df.empty:
        raise SystemExit("Nenhum dado retornado (sem internet ou yfinance bloqueado?).")
    DATA_INTERIM.mkdir(parents=True, exist_ok=True)
    destino = DATA_INTERIM / "mercado_diario.csv"
    df.to_csv(destino)
    print(f"{len(df)} pregões salvos em {destino}")


if __name__ == "__main__":
    main()
