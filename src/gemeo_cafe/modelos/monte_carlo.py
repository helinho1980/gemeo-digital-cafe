"""Simulação de Monte Carlo bio-econômica (clima x preço) por hectare.

LIMITAÇÃO CONHECIDA (v0.1): ISC e preço são sorteados de forma INDEPENDENTE.
Na realidade clima (El Niño) e preço podem ser correlacionados. Tratar na Fase 3.
Valores padrão de custo/produtividade são PLACEHOLDERS: substituir por dados
reais (CONAB/produtores parceiros).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from gemeo_cafe.modelos.estresse_termico import calcular_k_florada


@dataclass
class ParametrosSafra:
    prod_potencial_sc_ha: float = 40.0
    irrigado: bool = False
    isc_medio: float = 18.0          # cenário climático (°C·dia)
    isc_desvio: float = 8.0
    preco_saca_brl: float = 1450.0   # preço futuro de referência (R$/sc)
    volatilidade_preco: float = 0.18  # sigma da log-normal
    custo_fixo_ha: float = 18000.0
    custo_colheita_por_saca: float = 220.0
    n_simulacoes: int = 5000
    semente: int = 42
    custo_irrigacao_brl_por_mm_ha: float = 0.0  # PREENCHER (energia+água+mão de obra)
    # parâmetros da sigmoide (a calibrar)
    isc_50: float = 25.0
    alpha: float = 0.15
    beta: float = 1.8


# Cenários climáticos pré-definidos (HIPÓTESES a calibrar com dados reais).
CENARIOS_CLIMA: dict[str, tuple[float, float]] = {
    "Normal (Histórico)": (10.0, 5.0),
    "El Niño Moderado": (18.0, 7.0),
    "El Niño Forte (Calor Crítico)": (28.0, 9.0),
}


@dataclass
class ResultadoSimulacao:
    produtividade_sc_ha: np.ndarray = field(repr=False)
    margem_brl_ha: np.ndarray = field(repr=False)
    lamina_mm: np.ndarray | None = field(default=None, repr=False)
    n_safras_base: int = 0

    def resumo(self) -> dict:
        m = self.margem_brl_ha
        return {
            "produtividade_media_sc_ha": round(float(self.produtividade_sc_ha.mean()), 2),
            "margem_media_brl_ha": round(float(m.mean()), 2),
            "pior_cenario_5pct_brl_ha": round(float(np.percentile(m, 5)), 2),
            "melhor_cenario_95pct_brl_ha": round(float(np.percentile(m, 95)), 2),
            "probabilidade_prejuizo_pct": round(float((m < 0).mean() * 100), 1),
        }


def _margem(prod: np.ndarray, p: ParametrosSafra, rng: np.random.Generator, custo_extra=0.0) -> np.ndarray:
    precos = rng.lognormal(np.log(p.preco_saca_brl), p.volatilidade_preco, p.n_simulacoes)
    receita = prod * precos
    custo = p.custo_fixo_ha + prod * p.custo_colheita_por_saca + custo_extra
    return receita - custo


def simular(p: ParametrosSafra) -> ResultadoSimulacao:
    """Versão v0.1: ISC sorteado de uma normal (cenários hipotéticos)."""
    rng = np.random.default_rng(p.semente)
    isc = np.maximum(0.0, rng.normal(p.isc_medio, p.isc_desvio, p.n_simulacoes))
    k = calcular_k_florada(isc, p.irrigado, p.isc_50, p.alpha, p.beta)
    prod = p.prod_potencial_sc_ha * k
    return ResultadoSimulacao(produtividade_sc_ha=prod, margem_brl_ha=_margem(prod, p, rng))


RECORTES = ("todos", "anos_quentes", "anos_secos")


def selecionar_safras(resumo: pd.DataFrame, recorte: str = "todos") -> pd.DataFrame:
    """Safras completas do histórico real, opcionalmente só as mais quentes ou mais secas."""
    if recorte not in RECORTES:
        raise ValueError(f"recorte deve ser um de {RECORTES}")
    df = resumo[resumo["completa"].astype(bool)]
    if recorte == "anos_quentes":
        df = df[df["isc_acumulado"] >= df["isc_acumulado"].quantile(0.75)]
    elif recorte == "anos_secos":
        df = df[df["isna_seq"] <= df["isna_seq"].quantile(0.25)]
    if len(df) < 3:
        raise ValueError("Poucas safras completas no histórico para simular (mínimo 3).")
    return df


def simular_historico(resumo: pd.DataFrame, p: ParametrosSafra, recorte: str = "todos") -> ResultadoSimulacao:
    """Reamostra safras REAIS (clima conjunto: calor + déficit hídrico) e sorteia o preço.

    Cada simulação escolhe uma safra do histórico e usa sua produtividade relativa
    (K térmico x K hídrico; irrigado só térmico) e a lâmina de irrigação daquele ano.
    Preço continua independente do clima (limitação conhecida).
    """
    base = selecionar_safras(resumo, recorte)
    rng = np.random.default_rng(p.semente)
    i = rng.integers(0, len(base), p.n_simulacoes)
    col = "prod_rel_irr" if p.irrigado else "prod_rel_seq"
    prod = p.prod_potencial_sc_ha * base[col].to_numpy(dtype=float)[i]
    lamina = base["lamina_irrigacao_set_mar_mm"].to_numpy(dtype=float)[i] if p.irrigado else None
    custo_extra = lamina * p.custo_irrigacao_brl_por_mm_ha if lamina is not None else 0.0
    return ResultadoSimulacao(produtividade_sc_ha=prod, margem_brl_ha=_margem(prod, p, rng, custo_extra),
                              lamina_mm=lamina, n_safras_base=len(base))
