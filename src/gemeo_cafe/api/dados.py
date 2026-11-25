"""Acesso aos arquivos gerados pelos scripts (data/processed)."""
from __future__ import annotations

import json
from functools import lru_cache

import pandas as pd
from fastapi import HTTPException

from gemeo_cafe import config

AVISO = "Rode antes: python scripts/05_balanco_hidrico.py --normalizar-isc"


@lru_cache(maxsize=16)
def _csv(caminho: str, mtime_ns: int, index_col: str) -> pd.DataFrame:
    return pd.read_csv(caminho, index_col=index_col, parse_dates=(index_col == "data"))


def _ler(nome: str, index_col: str) -> pd.DataFrame:
    p = config.DATA_PROCESSED / nome
    if not p.exists():
        raise HTTPException(status_code=503, detail=f"Arquivo {nome} não encontrado. {AVISO}")
    return _csv(str(p), p.stat().st_mtime_ns, index_col).copy()


def resumo_safras() -> pd.DataFrame:
    return _ler("resumo_safras.csv", "safra")


def balanco(sistema: str) -> pd.DataFrame:
    return _ler(f"balanco_hidrico_{'irr' if sistema == 'irrigado' else 'seq'}.csv", "data")


def parametros_modelo() -> dict:
    p = config.DATA_PROCESSED / "parametros_modelo.json"
    if not p.exists():
        raise HTTPException(status_code=503, detail=f"Arquivo parametros_modelo.json não encontrado. {AVISO}")
    return json.loads(p.read_text(encoding="utf-8"))
