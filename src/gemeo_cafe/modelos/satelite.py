import ee
import folium

def inicializar_gee(project_id="talhao-cafeeiro-garca-sp"):
    """Inicializa a API do Earth Engine vinculada ao projeto GCP."""
    try:
        ee.Initialize(project=project_id)
    except Exception:
        ee.Authenticate()
        ee.Initialize(project=project_id)

def obter_dados_recentes_talhao(lat=-22.2150, lon=-49.6550, dias_atras=30):
    """
    Busca a imagem Sentinel-2 mais recente com menos de 20% de nuvens
    sobre as coordenadas de Garça/SP.
    """
    inicializar_gee()

    # Ponto de interesse (Garça - SP) com um buffer de 1.5 km (talhão)
    ponto = ee.Geometry.Point([lon, lat])
    talhao = ponto.buffer(1500)

    # Coleção Sentinel-2 Surface Reflectance (Harmonized)
    colecao = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(talhao)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
        .sort("system:time_start", False) # Mais recente primeiro
    )

    imagem = colecao.first().clip(talhao)
    
    # Extrai a data da captura
    data_ms = imagem.get('system:time_start').getInfo()
    import datetime
    data_captura = datetime.datetime.fromtimestamp(data_ms / 1000).strftime('%d/%m/%Y')

    # Cálculos Espectrais
    # 1. NDVI (Biomassa / Vigor)
    ndvi = imagem.normalizedDifference(['B8', 'B4']).rename('NDVI')
    
    # 2. NDWI (Estresse hídrico / água foliar)
    ndwi = imagem.normalizedDifference(['B8', 'B11']).rename('NDWI')
    
    # 3. SAVI (Ajustado para solo exposto do cafezal)
    # SAVI = ((NIR - RED) / (NIR + RED + L)) * (1 + L)
    savi = imagem.expression(
        '((NIR - RED) / (NIR + RED + 0.5)) * 1.5', {
            'NIR': imagem.select('B8'),
            'RED': imagem.select('B4')
        }
    ).rename('SAVI')

    return imagem, ndvi, ndwi, savi, data_captura, [lat, lon]

def gerar_mapa_folium(lat=-22.2150, lon=-49.6550):
    """Gera um mapa interativo com camadas RGB, NDVI e NDWI."""
    imagem, ndvi, ndwi, savi, data_captura, centro = obter_dados_recentes_talhao(lat, lon)

    # Parâmetros de visualização
    vis_rgb = {'bands': ['B4', 'B3', 'B2'], 'min': 0, 'max': 3000}
    vis_ndvi = {'min': 0.1, 'max': 0.85, 'palette': ['blue', 'white', 'green']}
    vis_ndwi = {'min': -0.3, 'max': 0.4, 'palette': ['brown', 'yellow', 'cyan', 'blue']}

    # Criação do mapa Folium
    m = folium.Map(location=centro, zoom_start=15, tiles="CartoDB positron")

    def adicionar_ee_layer(ee_object, vis_params, name):
        map_id = ee.Image(ee_object).getMapId(vis_params)
        folium.raster_layers.TileLayer(
            tiles=map_id['tile_fetcher'].url_format,
            attr='Google Earth Engine / Copernicus',
            name=name,
            overlay=True,
            control=True
        ).add_to(m)

    # Adiciona as camadas comutáveis
    adicionar_ee_layer(imagem, vis_rgb, "Satélite Real (Cor Natural)")
    adicionar_ee_layer(ndvi, vis_ndvi, "Vigor Vegetativo (NDVI)")
    adicionar_ee_layer(ndwi, vis_ndwi, "Teor de Água Foliar (NDWI)")

    folium.LayerControl().add_to(m)
    return m, data_captura