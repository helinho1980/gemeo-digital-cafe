# Pendências e correções em relação ao diálogo original

## Problemas encontrados no material de origem (já corrigidos neste repositório)
| ID | Problema | Correção |
|---|---|---|
| C-01 | URL da NASA POWER truncada/errada (`nasa.gov?...`) | Endpoint correto: `https://power.larc.nasa.gov/api/temporal/daily/point` |
| C-02 | Dois esquemas SQL diferentes (v1 e v2) | Mantida a v2 (mais completa) + tabelas `colheitas_reais` e `fonte` |
| C-03 | Lógica da simulação duplicada (motor e Streamlit) | Centralizada em `modelos/monte_carlo.py` |
| C-04 | `yfinance` recente devolve colunas MultiIndex | `_fechamento()` trata o caso |
| C-05 | Valor -999 da NASA não tratado em todas as colunas | `normalizar_clima()` limpa todas |
| C-06 | Delta "(K−1)×100" no cartão do Streamlit confuso | Removido do MVP |
| C-07 | Link/URL do GEE truncado e `ee.Initialize()` sem projeto | `GEE_PROJECT` no `.env` |

## Pendências abertas
| ID | Pendência | Prioridade |
|---|---|---|
| P-01 | Criar repositório Git privado e fazer o primeiro commit | alta |
| P-02 | Validar T_crit = 34 °C e parâmetros ISC50/α/β na literatura | alta |
| P-03 | Verificar todas as referências de `06_referencias_a_verificar.md` | alta |
| P-04 | Gravar clima/mercado no PostgreSQL (hoje só CSV) | média |
| P-05 | Implementar `f(F_adubo)` (resposta à adubação) | média |
| P-06 | Testar `satelite_gee.py` com conta GEE e talhão real | média |
| P-07 | Custos reais (CONAB) no lugar dos placeholders | média |
| P-08 | Criar `pyproject.toml` (instalação `pip install -e .`) | baixa |
| P-09 | Correlação clima × preço no Monte Carlo | futura |
| P-10 | Confirmar com a instituição regras de IC/TCC e de Doutorado Direto | alta |
