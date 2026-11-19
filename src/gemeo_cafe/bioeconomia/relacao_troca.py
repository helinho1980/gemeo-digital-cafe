"""Relação de troca (barter): sacas de café necessárias por tonelada de insumo."""


def sacas_por_tonelada(preco_ton_brl: float, preco_saca_brl: float) -> float:
    if preco_saca_brl <= 0:
        raise ValueError("preco_saca_brl deve ser > 0")
    return preco_ton_brl / preco_saca_brl
