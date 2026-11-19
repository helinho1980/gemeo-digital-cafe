import pytest

from gemeo_cafe.bioeconomia.relacao_troca import sacas_por_tonelada
from gemeo_cafe.ingestao.clima_nasa_power import normalizar_clima
from gemeo_cafe.ingestao.mercado import paridade_saca_brl

import pandas as pd


def test_paridade_saca():
    # 300 c/lb, dólar 5,00 -> 3,00 US$/lb * 132,277 lb * 5 = R$ 1984,155
    assert paridade_saca_brl(300.0, 5.0) == pytest.approx(1984.155)


def test_relacao_de_troca():
    assert sacas_por_tonelada(3600, 1800) == 2.0
    with pytest.raises(ValueError):
        sacas_por_tonelada(3600, 0)


def test_normalizar_clima_remove_sentinela():
    bruto = pd.DataFrame(
        {"T2M_MAX": {"20250101": 30.0, "20250102": -999.0},
         "T2M_MIN": {"20250101": 18.0, "20250102": -999.0},
         "PRECTOTCORR": {"20250101": 2.0, "20250102": -999.0},
         "ALLSKY_SFC_SW_DWN": {"20250101": 20.0, "20250102": -999.0},
         "RH2M": {"20250101": 70.0, "20250102": -999.0}}
    )
    df = normalizar_clima(bruto)
    assert len(df) == 1 and df.index[0] == pd.Timestamp("2025-01-01")
