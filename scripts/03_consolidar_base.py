"""Une clima + mercado -> data/processed/base_cafe_bauru_garca.csv (lida pelo painel)."""
import pandas as pd

from gemeo_cafe.config import DATA_INTERIM, DATA_PROCESSED, DATA_RAW
from gemeo_cafe.ingestao.cepea import carregar_cepea
from gemeo_cafe.ingestao.consolidacao import consolidar_base


def _ler(nome: str) -> pd.DataFrame:
    arq = DATA_INTERIM / nome
    if not arq.exists():
        raise SystemExit(f"Falta {arq}. Rode antes: make ingestao-clima / make ingestao-mercado")
    return pd.read_csv(arq, index_col="data", parse_dates=True)


def main():
    arq_cepea = DATA_RAW / "preco_cepea.csv"
    cepea = carregar_cepea(arq_cepea) if arq_cepea.exists() else None
    base = consolidar_base(_ler("clima_diario.csv"), _ler("mercado_diario.csv"), cepea)
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    destino = DATA_PROCESSED / "base_cafe_bauru_garca.csv"
    base.to_csv(destino)
    print(f"{len(base)} linhas, {base.index.min().date()} a {base.index.max().date()} -> {destino}")


if __name__ == "__main__":
    main()
