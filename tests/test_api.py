import json

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from gemeo_cafe import config
from gemeo_cafe.modelos.balanco_hidrico import balanco_hidrico_diario
from gemeo_cafe.modelos.monte_carlo import ParametrosSafra, simular_historico
from gemeo_cafe.modelos.safras import resumo_por_safra


def _gerar(tmp_path):
    rng = np.random.default_rng(3)
    idx = pd.date_range("2014-01-01", "2024-12-31", name="data")
    doy = idx.dayofyear.to_numpy()
    clima = pd.DataFrame({
        "temp_max_c": 30 + 4 * np.cos(2 * np.pi * (doy - 15) / 365) + rng.normal(0, 2.5, len(idx)),
        "temp_min_c": 18.0,
        "precipitacao_mm": np.where(rng.random(len(idx)) < 0.3, rng.exponential(10, len(idx)), 0.0),
    }, index=idx)
    for nome, irr in [("seq", False), ("irr", True)]:
        balanco_hidrico_diario(clima, -22.2, irrigado=irr).to_csv(tmp_path / f"balanco_hidrico_{nome}.csv")
    r = resumo_por_safra(clima, -22.2, normalizar_isc=True)
    r.to_csv(tmp_path / "resumo_safras.csv")
    (tmp_path / "parametros_modelo.json").write_text(json.dumps({**r.attrs["parametros"], "cad_mm": 100.0}))
    return r


@pytest.fixture()
def cliente(tmp_path, monkeypatch):
    _gerar(tmp_path)
    monkeypatch.setattr(config, "DATA_PROCESSED", tmp_path)
    from gemeo_cafe.api.main import app
    return TestClient(app)


def test_saude_e_parametros(cliente):
    assert cliente.get("/saude").json()["arquivos"]["resumo_safras.csv"] is True
    j = cliente.get("/parametros").json()
    assert j["parametros"]["normalizar_isc"] is True and j["avisos"]


def test_safras_sequeiro_e_irrigado(cliente):
    s = cliente.get("/safras", params={"sistema": "sequeiro", "potencial_sc_ha": 50}).json()
    i = cliente.get("/safras", params={"sistema": "irrigado", "potencial_sc_ha": 50}).json()
    assert s["n"] >= 8 and s["safras"][0]["rotulo"].count("/") == 1
    assert all(0 <= x["produtividade_estimada_sc_ha"] <= 50 for x in s["safras"])
    assert all(a["produtividade_estimada_sc_ha"] >= b["produtividade_estimada_sc_ha"]
               for a, b in zip(i["safras"], s["safras"]))


def test_diario(cliente):
    j = cliente.get("/safras/2018/diario", params={"sistema": "irrigado"}).json()
    assert j["dias"] in (365, 366) and len(j["arm_mm"]) == j["dias"]
    assert cliente.get("/safras/1990/diario").status_code == 404


def test_simular(cliente):
    corpo = {"irrigado": False, "n_simulacoes": 2000}
    a = cliente.post("/simular", json=corpo).json()
    b = cliente.post("/simular", json=corpo).json()
    assert a["resumo"] == b["resumo"]                       # semente fixa -> reprodutível
    assert a["percentis_margem_brl_ha"]["p5"] <= a["percentis_margem_brl_ha"]["p95"]
    assert a["lamina_irrigacao_media_mm"] is None
    ir = cliente.post("/simular", json={**corpo, "irrigado": True, "custo_irrigacao_brl_por_mm_ha": 10.0}).json()
    assert ir["lamina_irrigacao_media_mm"] > 0
    quente = cliente.post("/simular", json={**corpo, "recorte": "anos_quentes"}).json()
    assert quente["base_historica"]["n_safras"] < a["base_historica"]["n_safras"]
    assert quente["resumo"]["produtividade_media_sc_ha"] <= a["resumo"]["produtividade_media_sc_ha"] + 1e-9


def test_simular_valida_entrada(cliente):
    assert cliente.post("/simular", json={"preco_saca_brl": -1}).status_code == 422
    assert cliente.post("/simular", json={"recorte": "invalido"}).status_code == 422


def test_relacao_troca(cliente):
    assert cliente.get("/relacao-troca", params={"preco_ton_brl": 3600, "preco_saca_brl": 1800}).json() == {"sacas_por_tonelada": 2.0}


def test_sem_dados_retorna_503(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_PROCESSED", tmp_path)
    from gemeo_cafe.api.main import app
    r = TestClient(app).get("/safras")
    assert r.status_code == 503 and "05_balanco_hidrico" in r.json()["detail"]


def test_simular_historico_sem_safras_suficientes():
    r = pd.DataFrame({"completa": [True, True], "isc_acumulado": [1, 2], "isna_seq": [.5, .6],
                      "prod_rel_seq": [.5, .6], "prod_rel_irr": [.9, .9], "lamina_irrigacao_set_mar_mm": [0, 0]})
    with pytest.raises(ValueError):
        simular_historico(r, ParametrosSafra())


def test_painel_html(cliente):
    r = cliente.get("/painel")
    assert r.status_code == 200 and "Gêmeo Digital do Café" in r.text
    assert cliente.get("/", follow_redirects=False).headers["location"] == "/painel"
