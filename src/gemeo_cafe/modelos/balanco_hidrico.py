"""Balanço hídrico diário, ETo e graus-dia para o cafeeiro arábica.

Método (simples e auditável, adequado a um primeiro gêmeo digital):
 - ETo: Hargreaves-Samani (precisa só de Tmax, Tmin e latitude; NASA POWER não traz
   vento aqui, o que inviabiliza Penman-Monteith FAO-56 por ora).
 - ETc = ETo * Kc (Kc mensal).
 - Reservatório de água do solo no estilo FAO-56: Ks = 1 enquanto o armazenamento
   (ARM) está acima de (1-p)*CAD; abaixo disso, Ks = ARM / ((1-p)*CAD).
   ETr = Ks * ETc.
 - Chuva total tratada como chuva efetiva (sem escoamento) e excesso acima da CAD
   drena. Simplificações a revisar na calibração.

PARÂMETROS-PLACEHOLDER (a calibrar com literatura local/orientador):
 - Kc: a literatura é muito dispersa (ex.: 0,6 médio em Clowes/1984; 0,73-1,25 por graus-dia
   em Lavras; Camargo trata ETp, ou seja Kc=1). Padrão aqui: 1,0 em todos os meses.
 - CAD: depende do solo/profundidade radicular (valores publicados vão de ~55 a ~90 mm
   em estudos de solo médio/Campinas). Padrão aqui: 100 mm (placeholder).
 - p (depleção crítica): 0,40 é o valor tabelado no FAO-56 para café (conferir).
 - Graus-dia: Tb = 10 °C (Ortolani et al.; Pezzopane et al. obtiveram 10,2 °C);
   a literatura traz limites superiores de ~32-34 °C. Padrão: Tsup = 32 °C.
Fases fenológicas (Camargo e Camargo, 2001): o ano fenológico começa em setembro;
fase 3 (florada, chumbinho, expansão) e fase 4 (granação) cobrem set-mar, janela em que o
déficit hídrico mais pesa na produção (JANELA_HIDRICA_MESES).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

GSC = 0.0820  # constante solar, MJ m-2 min-1 (FAO-56)

KC_MENSAL: dict[int, float] = {m: 1.0 for m in range(1, 13)}  # PLACEHOLDER
CAD_MM = 100.0                                                 # PLACEHOLDER
P_DEPLECAO = 0.40
TBASE_C = 10.0
TSUP_C = 32.0
JANELA_HIDRICA_MESES = (9, 10, 11, 12, 1, 2, 3)  # fases 3 e 4 (set-mar)


def radiacao_extraterrestre(lat_graus: float, dia_do_ano):
    """Ra em MJ m-2 dia-1 (FAO-56, eq. 21). Aceita escalar ou array."""
    phi = np.radians(lat_graus)
    j = np.asarray(dia_do_ano, dtype=float)
    dr = 1.0 + 0.033 * np.cos(2.0 * np.pi / 365.0 * j)
    delta = 0.409 * np.sin(2.0 * np.pi / 365.0 * j - 1.39)
    ws = np.arccos(np.clip(-np.tan(phi) * np.tan(delta), -1.0, 1.0))
    return (24.0 * 60.0 / np.pi) * GSC * dr * (
        ws * np.sin(phi) * np.sin(delta) + np.cos(phi) * np.cos(delta) * np.sin(ws)
    )


def et0_hargreaves(tmax, tmin, ra):
    """ETo diária (mm/dia) por Hargreaves-Samani. Sem calibração local."""
    tmax = np.asarray(tmax, dtype=float)
    tmin = np.asarray(tmin, dtype=float)
    tmed = (tmax + tmin) / 2.0
    amplitude = np.maximum(tmax - tmin, 0.0)
    return np.maximum(0.0, 0.0023 * (tmed + 17.8) * np.sqrt(amplitude) * 0.408 * ra)


def graus_dia(tmax, tmin, tbase: float = TBASE_C, tsup: float = TSUP_C):
    """Graus-dia pelo método da temperatura média, truncada em [tbase, tsup]."""
    tmed = (np.asarray(tmax, dtype=float) + np.asarray(tmin, dtype=float)) / 2.0
    return np.clip(np.minimum(tmed, tsup) - tbase, 0.0, None)


def graus_dia_acumulados(clima: pd.DataFrame, **kw) -> pd.Series:
    """Série de GD diários (índice = data) a partir de temp_max_c e temp_min_c."""
    return pd.Series(graus_dia(clima["temp_max_c"], clima["temp_min_c"], **kw),
                     index=clima.index, name="gd")


def balanco_hidrico_diario(
    clima: pd.DataFrame,
    latitude: float,
    cad_mm: float = CAD_MM,
    p: float = P_DEPLECAO,
    kc_mensal: dict[int, float] | None = None,
    irrigado: bool = False,
) -> pd.DataFrame:
    """Balanço sequencial. clima: índice de datas + temp_max_c, temp_min_c, precipitacao_mm.

    Linhas sem Tmax/Tmin são descartadas; chuva ausente vira 0 (documentar na análise).
    Se irrigado=True, reabastece até a CAD quando o armazenamento cai abaixo de
    (1-p)*CAD, e registra a lâmina em irrigacao_mm (ETr = ETc sempre).
    """
    kc_mensal = kc_mensal or KC_MENSAL
    df = clima.copy()
    df.index = pd.to_datetime(df.index)
    df = df.sort_index().dropna(subset=["temp_max_c", "temp_min_c"])
    chuva = df["precipitacao_mm"].fillna(0.0).to_numpy(dtype=float)

    ra = radiacao_extraterrestre(latitude, df.index.day_of_year.to_numpy())
    et0 = et0_hargreaves(df["temp_max_c"], df["temp_min_c"], ra)
    kc = df.index.month.map(kc_mensal).to_numpy(dtype=float)
    etc = et0 * kc

    n = len(df)
    arm = np.empty(n)
    etr = np.empty(n)
    exc = np.zeros(n)
    irr = np.zeros(n)
    limiar = (1.0 - p) * cad_mm
    atual = cad_mm  # começa com solo cheio (descartar o 1º ano como aquecimento do modelo)
    for i in range(n):
        if irrigado and atual < limiar:
            irr[i] = cad_mm - atual
            atual = cad_mm
        ks = 1.0 if atual >= limiar else atual / limiar
        etr[i] = ks * etc[i]
        atual = atual + chuva[i] - etr[i]
        if atual > cad_mm:
            exc[i] = atual - cad_mm
            atual = cad_mm
        arm[i] = atual

    return pd.DataFrame(
        {"et0_mm": et0, "kc": kc, "etc_mm": etc, "etr_mm": etr,
         "deficit_mm": etc - etr, "chuva_mm": chuva, "arm_mm": arm,
         "excedente_mm": exc, "irrigacao_mm": irr},
        index=df.index,
    )


def calcular_k_hidrico(isna, ky: float = 1.0):
    """Retenção produtiva pelo déficit hídrico: 1 - Ky*(1 - ETr/ETc), limitada a [0, 1].

    Forma de Doorenbos e Kassam (FAO-33). Ky é PLACEHOLDER (1,0): para o café existe
    calibração local (Arruda e Grande, 2003, Campinas) e o Ky cresce com a idade da lavoura.
    """
    k = 1.0 - ky * (1.0 - np.asarray(isna, dtype=float))
    k = np.clip(k, 0.0, 1.0)
    return float(k) if np.ndim(k) == 0 else k
