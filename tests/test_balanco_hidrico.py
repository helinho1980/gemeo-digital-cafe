import numpy as np
import pandas as pd
import pytest

from gemeo_cafe.modelos.balanco_hidrico import (
    balanco_hidrico_diario, calcular_k_hidrico, et0_hargreaves, graus_dia,
    radiacao_extraterrestre,
)
from gemeo_cafe.modelos.safras import ano_safra, resumo_por_safra


def _clima(inicio, fim, tmax=30.0, tmin=18.0, chuva=0.0):
    idx = pd.date_range(inicio, fim, name="data")
    return pd.DataFrame({"temp_max_c": tmax, "temp_min_c": tmin, "precipitacao_mm": chuva}, index=idx)


def test_ra_exemplo_fao56():
    # FAO-56, exemplo 8: 3 de setembro (dia 246) a 20 °S -> 32,2 MJ m-2 dia-1
    assert radiacao_extraterrestre(-20.0, 246) == pytest.approx(32.2, abs=0.3)


def test_et0_faixa_plausivel_verao():
    ra = radiacao_extraterrestre(-22.2, 15)
    assert 4.0 < et0_hargreaves(30.0, 18.0, ra) < 6.5


def test_graus_dia():
    assert graus_dia(30, 20) == pytest.approx(15.0)       # média 25, base 10
    assert graus_dia(12, 4) == 0.0                         # média abaixo da base
    assert graus_dia(44, 36) == pytest.approx(22.0)        # média 40 limitada a 32


def test_balanco_conserva_massa_sequeiro():
    c = _clima("2024-01-01", "2024-03-31", chuva=0.0)
    c.iloc[10:15, 2] = 40.0  # algumas chuvas fortes
    b = balanco_hidrico_diario(c, -22.2, cad_mm=100.0)
    variacao = b["arm_mm"].iloc[-1] - 100.0  # começa cheio
    entradas = b["chuva_mm"].sum() + b["irrigacao_mm"].sum()
    saidas = b["etr_mm"].sum() + b["excedente_mm"].sum()
    assert variacao == pytest.approx(entradas - saidas, abs=1e-6)
    assert (b["arm_mm"] >= 0).all() and (b["arm_mm"] <= 100.0 + 1e-9).all()
    assert (b["etr_mm"] <= b["etc_mm"] + 1e-9).all()


def test_seca_gera_deficit_e_irrigado_zera():
    c = _clima("2024-01-01", "2024-03-31", chuva=0.0)
    seq = balanco_hidrico_diario(c, -22.2, irrigado=False)
    irr = balanco_hidrico_diario(c, -22.2, irrigado=True)
    assert seq["deficit_mm"].sum() > 50
    assert irr["deficit_mm"].sum() == pytest.approx(0.0, abs=1e-9)
    assert irr["irrigacao_mm"].sum() > 0


def test_chuva_abundante_enche_solo_e_gera_excedente():
    c = _clima("2024-01-01", "2024-01-31", chuva=30.0)
    b = balanco_hidrico_diario(c, -22.2)
    assert b["arm_mm"].iloc[-1] == pytest.approx(100.0)
    assert b["excedente_mm"].sum() > 0 and b["deficit_mm"].sum() == pytest.approx(0.0, abs=1e-9)


def test_k_hidrico():
    assert calcular_k_hidrico(1.0) == 1.0
    assert calcular_k_hidrico(0.5, ky=1.0) == pytest.approx(0.5)
    assert calcular_k_hidrico(0.0, ky=1.5) == 0.0  # limitado em 0
    assert calcular_k_hidrico(np.array([1.0, 0.8])).shape == (2,)


def test_ano_safra():
    idx = pd.to_datetime(["2024-08-31", "2024-09-01", "2025-03-31"])
    assert list(ano_safra(idx)) == [2023, 2024, 2024]


def test_resumo_por_safra_seca_prejudica_sequeiro_e_irrigado_protege():
    chuvoso = _clima("2022-09-01", "2023-06-30", tmax=29.0, tmin=17.0, chuva=8.0)
    seco = _clima("2023-09-01", "2024-06-30", tmax=36.0, tmin=19.0, chuva=0.0)
    r = resumo_por_safra(pd.concat([chuvoso, seco]), latitude=-22.2)
    assert {2022, 2023} <= set(r.index) and r.loc[[2022, 2023], "completa"].all()
    assert r.loc[2023, "isna_seq"] < r.loc[2022, "isna_seq"]
    assert r.loc[2023, "prod_rel_seq"] < r.loc[2022, "prod_rel_seq"]
    assert (r["prod_rel_irr"] >= r["prod_rel_seq"]).all()
    assert r["prod_rel_seq"].between(0, 1).all()
    assert r.loc[2022, "gd_set_jun"] > 0


def test_normalizar_isc_mediana_90_e_p90_50():
    from gemeo_cafe.modelos.safras import normalizar_parametros_termicos
    from gemeo_cafe.modelos.estresse_termico import calcular_k_florada
    isc = pd.Series(np.linspace(10, 220, 17))
    par = normalizar_parametros_termicos(isc)
    assert calcular_k_florada(isc.quantile(0.5), **par) == pytest.approx(0.9, abs=1e-6)
    assert calcular_k_florada(isc.quantile(0.9), **par) == pytest.approx(0.5, abs=1e-6)


def test_resumo_com_normalizacao_evita_colapso():
    rng = np.random.default_rng(0)
    idx = pd.date_range("2015-09-01", "2023-06-30", name="data")
    clima = pd.DataFrame({"temp_max_c": 33 + rng.normal(0, 3, len(idx)), "temp_min_c": 20.0,
                          "precipitacao_mm": rng.exponential(3, len(idx))}, index=idx)
    r = resumo_por_safra(clima, latitude=-22.2, normalizar_isc=True)
    assert r["k_termico_irr"].min() > 0.05 and r["k_termico_seq"].max() > 0.8
    assert r.attrs["parametros"]["normalizar_isc"] is True
