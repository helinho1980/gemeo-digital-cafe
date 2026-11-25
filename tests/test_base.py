import pandas as pd
from sqlalchemy import create_engine, text

from gemeo_cafe.db.carga import carregar_tabela
from gemeo_cafe.ingestao.consolidacao import consolidar_base


def _dados():
    clima = pd.DataFrame({"temp_max_c": [30.0] * 4, "precipitacao_mm": 0.0},
                         index=pd.to_datetime(["2025-01-03", "2025-01-04", "2025-01-05", "2025-01-06"]))
    mercado = pd.DataFrame({"cafe_cents_lb": [300.0, 310.0]},
                           index=pd.to_datetime(["2025-01-03", "2025-01-06"]))
    return clima, mercado


def test_consolidar_propaga_fim_de_semana():
    base = consolidar_base(*_dados())
    assert len(base) == 4 and base.index.name == "data"
    assert base.loc["2025-01-04", "cafe_cents_lb"] == 300.0  # sábado herda sexta
    assert base.loc["2025-01-06", "cafe_cents_lb"] == 310.0


def test_carga_substitui_sem_duplicar():
    clima, _ = _dados()
    eng = create_engine("sqlite://")
    carregar_tabela(clima, "clima_diario", eng)
    assert carregar_tabela(clima, "clima_diario", eng) == 4
    with eng.connect() as c:
        assert c.execute(text("SELECT COUNT(*) FROM clima_diario")).scalar() == 4


def test_consolidar_com_cepea():
    from gemeo_cafe.ingestao.cepea import carregar_cepea  # noqa: F401
    clima, mercado = _dados()
    cepea = pd.DataFrame({"cepea_saca_brl": [1800.0]}, index=pd.to_datetime(["2025-01-03"]))
    base = consolidar_base(clima, mercado, cepea)
    assert base.loc["2025-01-05", "cepea_saca_brl"] == 1800.0


def test_cepea_csv_e_formato_site(tmp_path):
    import pytest
    from gemeo_cafe.ingestao.cepea import carregar_cepea
    f = tmp_path / "c.csv"
    f.write_text("Data,À vista R$\n02/01/2025,\"1.850,50\"\n03/01/2025,\"1.860,00\"\n", encoding="utf-8")
    d = carregar_cepea(f)
    assert d.loc["2025-01-02", "cepea_saca_brl"] == 1850.50
    ex = tmp_path / "e.csv"
    ex.write_text("data,preco_saca_brl,fonte\n2025-01-02,1800,EXEMPLO_SINTETICO\n")
    with pytest.warns(UserWarning):
        carregar_cepea(ex)


def test_cepea_iso_nao_inverte_dia_mes(tmp_path):
    from gemeo_cafe.ingestao.cepea import carregar_cepea
    f = tmp_path / "i.csv"
    f.write_text("data,preco_saca_brl,fonte\n2025-09-01,1850.0,real\n")
    assert carregar_cepea(f).index[0] == pd.Timestamp("2025-09-01")


def test_cepea_windows1252_ponto_e_virgula_e_titulos(tmp_path):
    """Formato típico de CSV salvo no Windows/Excel brasileiro."""
    from gemeo_cafe.ingestao.cepea import carregar_cepea
    f = tmp_path / "w.csv"
    conteudo = ("Indicador do Café Arábica CEPEA/ESALQ;;\n"
                "Fonte: Cepea;;\n"
                "Data;À vista R$;À vista US$\n"
                "02/01/2025;1.850,50;300,10\n"
                "03/01/2025;1.860,00;301,20\n")
    f.write_bytes(conteudo.encode("cp1252"))
    d = carregar_cepea(f)
    assert len(d) == 2 and d.loc["2025-01-03", "cepea_saca_brl"] == 1860.0


def test_cepea_excel_com_titulos(tmp_path):
    from gemeo_cafe.ingestao.cepea import carregar_cepea
    f = tmp_path / "x.xlsx"
    pd.DataFrame([["Indicador arábica", None], ["Data", "À vista R$"],
                  [pd.Timestamp("2025-01-02"), 1850.5], [pd.Timestamp("2025-01-03"), 1860.0]]
                 ).to_excel(f, header=False, index=False)
    d = carregar_cepea(f)
    assert d.loc["2025-01-02", "cepea_saca_brl"] == 1850.5
