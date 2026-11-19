"""Ingestão Sentinel-2 via Google Earth Engine: NDVI e NDWI por talhão.

Requer (Sprint 3): pip install earthengine-api  e  `earthengine authenticate`.
O import de `ee` é feito dentro das funções para não quebrar o resto do projeto.
"""
from __future__ import annotations

import pandas as pd

from gemeo_cafe.config import GEE_PROJECT


def inicializar():
    import ee

    try:
        ee.Initialize(project=GEE_PROJECT or None)
    except Exception:
        ee.Authenticate()
        ee.Initialize(project=GEE_PROJECT or None)
    return ee


def extrair_serie_talhao(
    coordenadas_poligono: list[list[float]],
    inicio: str,
    fim: str,
    max_nuvens_pct: float = 20.0,
) -> pd.DataFrame:
    """coordenadas_poligono: pares [lon, lat] fechando o contorno do talhão."""
    ee = inicializar()
    geom = ee.Geometry.Polygon([coordenadas_poligono])

    def mascarar_nuvens(img):
        qa = img.select("QA60")
        limpa = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        return img.updateMask(limpa).divide(10000)

    def indices(img):
        ndvi = img.normalizedDifference(["B8", "B4"]).rename("NDVI")
        ndwi = img.normalizedDifference(["B8", "B11"]).rename("NDWI")
        return img.addBands([ndvi, ndwi])

    colecao = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(geom)
        .filterDate(inicio, fim)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", max_nuvens_pct))
        .map(mascarar_nuvens)
        .map(indices)
    )

    def estatisticas(img):
        data = ee.Date(img.get("system:time_start")).format("YYYY-MM-dd")
        s = img.select(["NDVI", "NDWI"]).reduceRegion(
            reducer=ee.Reducer.mean(), geometry=geom, scale=10, maxPixels=1e9
        )
        return ee.Feature(
            None,
            {"data_imagem": data, "ndvi_medio": s.get("NDVI"), "ndwi_medio": s.get("NDWI")},
        )

    feats = colecao.map(estatisticas).getInfo()["features"]
    regs = [f["properties"] for f in feats if f["properties"].get("ndvi_medio") is not None]
    df = pd.DataFrame(regs)
    if df.empty:
        return df
    df["data_imagem"] = pd.to_datetime(df["data_imagem"])
    df = df.sort_values("data_imagem").drop_duplicates("data_imagem").set_index("data_imagem")
    return df.round(4)
