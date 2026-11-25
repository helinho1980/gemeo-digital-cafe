"""Balanço hídrico diário + resumo por safra a partir da base consolidada.

Gera em data/processed/: balanco_hidrico_seq.csv, balanco_hidrico_irr.csv, resumo_safras.csv
"""
import argparse
import json

import pandas as pd

from gemeo_cafe.config import DATA_PROCESSED, LATITUDE
from gemeo_cafe.modelos.balanco_hidrico import balanco_hidrico_diario
from gemeo_cafe.modelos.safras import resumo_por_safra


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ky", type=float, default=1.0, help="fator de resposta ao déficit (placeholder 1.0)")
    ap.add_argument("--cad", type=float, default=100.0, help="capacidade de água disponível, mm (placeholder)")
    ap.add_argument("--tcrit", type=float, default=None, help="temperatura crítica na florada, °C")
    ap.add_argument("--isc50", type=float, default=25.0, help="ISC com 50%% de perda (placeholder)")
    ap.add_argument("--alpha", type=float, default=0.15, help="inclinação da sigmoide (placeholder)")
    ap.add_argument("--normalizar-isc", action="store_true",
                    help="calibração PROVISÓRIA: ano mediano K=0,9; ano P90 K=0,5 (usa o histórico)")
    a = ap.parse_args()

    arq = DATA_PROCESSED / "base_cafe_bauru_garca.csv"
    if not arq.exists():
        raise SystemExit(f"Falta {arq}. Rode antes: python scripts/03_consolidar_base.py")
    base = pd.read_csv(arq, index_col="data", parse_dates=True)

    for nome, irrigado in [("seq", False), ("irr", True)]:
        bh = balanco_hidrico_diario(base, LATITUDE, cad_mm=a.cad, irrigado=irrigado)
        bh.to_csv(DATA_PROCESSED / f"balanco_hidrico_{nome}.csv")
    resumo = resumo_por_safra(base, LATITUDE, ky=a.ky, cad_mm=a.cad, temp_critica=a.tcrit,
                              isc_50=a.isc50, alpha=a.alpha, normalizar_isc=a.normalizar_isc)
    params = {**resumo.attrs["parametros"], "cad_mm": a.cad, "kc_mensal": 1.0}
    (DATA_PROCESSED / "parametros_modelo.json").write_text(json.dumps(params, indent=2), encoding="utf-8")
    resumo.to_csv(DATA_PROCESSED / "resumo_safras.csv")

    comp = resumo[resumo["completa"]]
    print(f"{len(resumo)} safras ({len(comp)} completas) -> {DATA_PROCESSED / 'resumo_safras.csv'}")
    print("parâmetros:", params)
    cols = ["isc_acumulado", "gd_set_jun", "isna_seq", "prod_rel_seq", "prod_rel_irr"]
    print(comp[cols].tail(8).to_string())


if __name__ == "__main__":
    main()
