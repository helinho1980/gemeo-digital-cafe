import numpy as np
import pandas as pd

from gemeo_cafe.modelos.estresse_termico import calcular_isc_historico, calcular_k_florada


def test_isc_exemplo_do_rascunho():
    # 4 dias a 37 °C em outubro -> (37-34)*4 = 12 °C·dia
    idx = pd.to_datetime(["2025-10-01", "2025-10-02", "2025-10-03", "2025-10-04", "2025-12-01"])
    df = pd.DataFrame({"temp_max_c": [37, 37, 37, 37, 40], "precipitacao_mm": 0.0}, index=idx)
    r = calcular_isc_historico(df)
    assert r.loc[2025, "isc_acumulado"] == 12  # dezembro fica fora da janela
    assert r.loc[2025, "dias_acima_limiar"] == 4


def test_k_decresce_com_isc():
    assert calcular_k_florada(0) > calcular_k_florada(25) > calcular_k_florada(60)


def test_k_em_isc50_sequeiro_e_meio():
    assert abs(calcular_k_florada(25.0, irrigado=False) - 0.5) < 1e-9


def test_irrigado_retem_mais():
    assert calcular_k_florada(30, irrigado=True) > calcular_k_florada(30, irrigado=False)


def test_vetorizado_e_limites():
    k = calcular_k_florada(np.array([0, 10, 100]))
    assert k.shape == (3,) and ((k > 0) & (k < 1)).all()
