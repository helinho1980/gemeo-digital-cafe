"""Conexão com o PostgreSQL/PostGIS."""
from sqlalchemy import create_engine

from gemeo_cafe.config import url_banco


def get_engine():
    return create_engine(url_banco(), future=True)
