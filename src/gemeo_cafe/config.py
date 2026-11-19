"""Configurações centrais, lidas do .env (ver .env.example)."""
import os
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[2]
load_dotenv(RAIZ / ".env")

DATA_RAW = RAIZ / "data" / "raw"
DATA_INTERIM = RAIZ / "data" / "interim"
DATA_PROCESSED = RAIZ / "data" / "processed"

LATITUDE = float(os.getenv("LATITUDE", "-22.2108"))
LONGITUDE = float(os.getenv("LONGITUDE", "-49.6553"))
GEE_PROJECT = os.getenv("GEE_PROJECT", "")

# Constantes agronômico-financeiras
LIBRAS_POR_SACA = 132.277  # 60 kg em libras-peso
TEMP_CRITICA_FLORADA_C = 34.0
JANELA_FLORADA_MESES = (9, 10, 11)  # set-nov


def url_banco() -> str:
    u = os.getenv("POSTGRES_USER", "gemeo")
    p = os.getenv("POSTGRES_PASSWORD", "")
    h = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB", "gemeo_cafe")
    return f"postgresql+psycopg2://{u}:{p}@{h}:{port}/{db}"
