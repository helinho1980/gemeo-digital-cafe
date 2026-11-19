from gemeo_cafe.modelos.monte_carlo import ParametrosSafra, simular


def test_reprodutivel_com_mesma_semente():
    a = simular(ParametrosSafra()).resumo()
    b = simular(ParametrosSafra()).resumo()
    assert a == b


def test_irrigado_nao_pior_que_sequeiro_sob_calor():
    kw = dict(isc_medio=28.0, isc_desvio=9.0)
    seq = simular(ParametrosSafra(irrigado=False, **kw)).resumo()
    irr = simular(ParametrosSafra(irrigado=True, **kw)).resumo()
    assert irr["produtividade_media_sc_ha"] > seq["produtividade_media_sc_ha"]


def test_produtividade_nunca_excede_potencial():
    r = simular(ParametrosSafra(prod_potencial_sc_ha=40))
    assert r.produtividade_sc_ha.max() <= 40
