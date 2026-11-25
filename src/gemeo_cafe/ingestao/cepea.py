"""Leitor do indicador CEPEA/ESALQ do café arábica (R$/saca de 60 kg).

Aceita:
 - data/raw/preco_cepea.csv no formato: data,preco_saca_brl,fonte
 - planilha baixada do site do CEPEA (.xls/.xlsx/.csv) com colunas 'Data' e
   'À vista R$' (detecção por nome; confira o resultado na 1ª vez que usar).
Linhas com fonte começando por 'EXEMPLO' são dados fictícios de teste.
"""
from __future__ import annotations

import io
import warnings
from pathlib import Path

import pandas as pd


def _achar_coluna(df: pd.DataFrame, *termos: str) -> str:
    for col in df.columns:
        nome = str(col).lower()
        if all(t in nome for t in termos):
            return col
    raise ValueError(f"Coluna com {termos} não encontrada em {list(df.columns)}")


def _para_numero(s: pd.Series) -> pd.Series:
    if not pd.api.types.is_numeric_dtype(s):
        s = s.astype(str)
        br = s.str.contains(",", regex=False)  # só trata '1.850,50' como formato brasileiro
        s = s.where(~br, s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False))
    return pd.to_numeric(s, errors="coerce")


def _para_data(s: pd.Series) -> pd.Series:
    """ISO (2025-09-01) é lido como ano-mês-dia; o resto como dia/mês/ano."""
    txt = s.astype(str).str.strip()
    iso = txt.str.match(r"^\d{4}-\d{2}-\d{2}")
    out = pd.to_datetime(txt.where(iso), errors="coerce")
    return out.fillna(pd.to_datetime(txt.where(~iso), dayfirst=True, errors="coerce"))


def _ler_bruto(caminho: Path) -> pd.DataFrame:
    """Lê Excel ou CSV sem cabeçalho (tudo cru), tolerando UTF-8/Windows-1252 e ';' ou ','."""
    if caminho.suffix.lower() in {".xls", ".xlsx"}:
        return pd.read_excel(caminho, header=None)
    txt = None
    for enc in ("utf-8-sig", "cp1252"):
        try:
            txt = caminho.read_text(encoding=enc)
            break
        except UnicodeDecodeError:
            continue
    if txt is None:
        raise ValueError(f"Não consegui decodificar {caminho.name} (UTF-8 nem Windows-1252)")
    linhas = txt.splitlines()
    cab = next((l for l in linhas[:30] if "data" in l.lower()), linhas[0] if linhas else "")
    sep = ";" if cab.count(";") > cab.count(",") else ","
    return pd.read_csv(io.StringIO(txt), sep=sep, header=None, dtype=str)


def _aplicar_cabecalho(raw: pd.DataFrame) -> pd.DataFrame:
    """Acha a linha de cabeçalho (a que tem uma célula 'Data') e descarta títulos acima dela."""
    for i in range(min(30, len(raw))):
        if any(str(v).strip().lower() == "data" for v in raw.iloc[i]):
            df = raw.iloc[i + 1:].copy()
            df.columns = [str(c).strip() for c in raw.iloc[i]]
            return df.reset_index(drop=True)
    raise ValueError("Cabeçalho com a coluna 'Data' não encontrado nas primeiras 30 linhas")


def carregar_cepea(caminho: str | Path) -> pd.DataFrame:
    """Retorna DataFrame indexado por 'data' com a coluna cepea_saca_brl."""
    caminho = Path(caminho)
    df = _aplicar_cabecalho(_ler_bruto(caminho))

    col_data = _achar_coluna(df, "data")
    try:
        col_preco = _achar_coluna(df, "preco_saca")
    except ValueError:
        col_preco = _achar_coluna(df, "vista", "r$")

    out = pd.DataFrame(
        {
            "data": _para_data(df[col_data]),
            "cepea_saca_brl": _para_numero(df[col_preco]),
        }
    )
    if "fonte" in df.columns and df["fonte"].astype(str).str.startswith("EXEMPLO").any():
        warnings.warn(f"{caminho.name} contém dados FICTÍCIOS (fonte=EXEMPLO). "
                      "Substitua pela série real do CEPEA antes de analisar.", stacklevel=2)
    out = out.dropna().drop_duplicates("data").sort_values("data").set_index("data")
    return out
