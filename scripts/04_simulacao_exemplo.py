"""Compara talhão sequeiro vs irrigado sob El Niño forte (parâmetros ainda não calibrados)."""
from gemeo_cafe.modelos.monte_carlo import CENARIOS_CLIMA, ParametrosSafra, simular

if __name__ == "__main__":
    media, desvio = CENARIOS_CLIMA["El Niño Forte (Calor Crítico)"]
    for irrigado in (False, True):
        r = simular(ParametrosSafra(irrigado=irrigado, isc_medio=media, isc_desvio=desvio)).resumo()
        print("Irrigado" if irrigado else "Sequeiro", r)
