# Roadmap

## Fases do produto
| Fase | Foco | Entregável (MVP) |
|---|---|---|
| 1 – Base e Mercado | Estrutura de dados, painel econômico | Cadastro de talhões, histórico de custos, calculadora de relação de troca |
| 2 – Monitoramento | Camada espacial e climática | Satélite + clima por talhão, alertas de anomalia hídrica/queda de vigor |
| 3 – Simulação | O gêmeo digital de fato | Preditivo clima + manejo + mercado: quebra de safra, irrigação, ponto de trava |

## Sprints iniciais (2 semanas cada)
**Sprint 1 – Ambiente e dados históricos**
- [x] Estrutura do repositório (este projeto)
- [ ] Repositório Git privado criado (GitHub/GitLab)
- [ ] `make db-up` com PostGIS funcionando
- [ ] Rodar scripts 01–03 e conferir `data/processed/base_cafe_bauru_garca.csv`
- [ ] Gravar clima e mercado no banco (hoje só salva CSV)

**Sprint 2 – Inteligência agronômica e financeira**
- [ ] Notebook exploratório: secas históricas × preço em R$
- [ ] Implementar graus-dia e balanço hídrico (`modelos/balanco_hidrico.py`) com base em literatura
- [ ] Tabela de custos de produção (CONAB) → margem histórica/ha

**Sprint 3 – Camada espacial e MVP visual**
- [ ] Conta Google Earth Engine; testar `satelite_gee.py` num talhão real
- [ ] Refinar painel (3 abas) com dados reais

**Sprint 4 – Ponte com o mundo real**
- [ ] Mapear 3 contatos: agrônomo, produtor aberto a tecnologia, professor/pesquisador orientador
- [ ] Conversa de 20 min mostrando o protótipo (usar `04_roteiro_entrevista.md`)

## Macro 2026–2030
Ver `00_projeto_pesquisa.md`, seção 5.
