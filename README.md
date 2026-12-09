# Precificação de imóveis para Airbnb em São Paulo

Quais imóveis à venda em São Paulo são as melhores opções para montar um Airbnb? O projeto combina várias fontes
de dados para avaliar imóveis e regiões pelo **retorno do investimento, ajustado pelo risco de crime e pela
atratividade turística**.

Desenvolvido para a disciplina **SSC0957 — Prática em Ciência de Dados II**.

## A pergunta

> Quais regiões e perfis de imóvel em São Paulo maximizam o retorno esperado de um Airbnb, depois de ajustar o
> retorno pelo risco de crime e pela atratividade turística do entorno?

Em vez de só listar imóveis baratos, o projeto trata a decisão como uma **otimização espacial com vários
critérios**, seguindo a cadeia:

```
custo → receita do Airbnb → atratividade turística → risco de crime → decisão de investimento
```

## Como ler este repositório

Roteiro sugerido, na ordem em que o trabalho foi feito:

| # | Etapa | O que ler |
|---|---|---|
| 1 | Visão geral e decisões | [`obsidian-vault/01 - Project Overview.md`](<obsidian-vault/01 - Project Overview.md>), [`05 - Methodology.md`](<obsidian-vault/05 - Methodology.md>) e [`09 - Spatial Aggregation.md`](<obsidian-vault/09 - Spatial Aggregation.md>) (por que distrito, como as fontes se juntam) |
| 2 | Dados e agregação | [`notebooks/aggregation.ipynb`](notebooks/aggregation.ipynb), [`docs/data-dictionary-aggregation.md`](docs/data-dictionary-aggregation.md), [`docs/crime-crosswalk-review.md`](docs/crime-crosswalk-review.md) (delegacia → distrito) e [`docs/crime-sensitivity.md`](docs/crime-sensitivity.md) |
| 3 | Análise exploratória | [`notebooks/eda_agregado.ipynb`](notebooks/eda_agregado.ipynb), [`notebooks/eda_espacial.ipynb`](notebooks/eda_espacial.ipynb) com o texto em [`docs/eda-espacial.md`](docs/eda-espacial.md) (Moran, LISA, Getis-Ord) e [`notebooks/imageAnalysis/`](notebooks/imageAnalysis/) (fotos e avaliações) |
| 4 | Modelagem | [`modelagem/README.md`](modelagem/README.md): duas modelagens, cada uma na pasta do autor (abaixo) |
| 5 | Cronograma | [`docs/TIMELINE.md`](docs/TIMELINE.md) |

### Modelagem (Fase 3)

| Pasta | Autor | O que responde |
|---|---|---|
| [`modelagem/yusuke/`](modelagem/yusuke/) | Vinicio Yusuke | **Quanto uma casa específica renderia no Airbnb:** diária, ocupação e receita anual com faixa de incerteza. **Onde investir:** ordenação não dominada (Pareto) dos distritos e de microrregiões de 400 m no centro, sem pesos entre os critérios |
| [`modelagem/leonardo/`](modelagem/leonardo/) | Leonardo Runho | **Receita esperada por anúncio** (modelo hedônico em dois estágios) e **score composto de investimento** por distrito × perfil, com bootstrap, sorteio de pesos e cenários |

## Principais resultados

- **Diária** (`modelagem/yusuke`): R² ≈ 0,53 no log do preço e erro mediano ≈ 18%, com validação agrupada por
  anfitrião. O intervalo de 80% é calibrado (regressão quantílica conformal).
- **Receita anual:** sem viés, mas com faixa larga. A ocupação depende da operação do anfitrião e não dos
  atributos da casa, então é tratada como distribuição, não como previsão.
- **Onde investir (Pareto):** Liberdade, Bela Vista, Sé e República estão na frente 1 dos distritos. Dentro
  deles, a melhor microrregião é a célula C037, na República (venal mais baixo da área e 87% de chance de o anúncio
  engrenar).
- **Modelo hedônico** (`modelagem/leonardo`): R² ≈ 0,25 no log da receita dos anúncios ativos e AUC ≈ 0,79 para
  prever se o anúncio fica ativo. O score por pesos é sensível à escolha dos pesos, o que a análise de
  sensibilidade quantifica.

## Fontes de dados

| Fonte | Papel | O que fornece |
|---|---|---|
| IPTU-SP + GeoSampa | Custo (base) | Valor venal por m², área e idade de todo o cadastro imobiliário (~3,8 milhões de linhas), ligado ao distrito pela quadra fiscal (99,94%) |
| FipeZAP | Validação de preço (avaliado, não usado) | Índice histórico de preços e tendência; só existe para a cidade inteira |
| Inside Airbnb (São Paulo) | Receita | Diária, ocupação estimada e atributos dos anúncios |
| Google Places / TripAdvisor | Turismo | Pontos de interesse, localização e notas (os POIs do OpenStreetMap são usados enquanto não houver chave do Google Places) |
| Google Street View | Imagens de rua | Análise de segurança a partir de imagens |
| SSP-SP + IBGE Censo 2022 | Risco | Ocorrências mensais por delegacia (DP), mapeadas para o distrito com uma tabela de correspondência revisada; taxas por 100 mil habitantes |

> **Sobre os dados imobiliários:** os valores do IPTU-SP são *fiscais* (valor venal), não preços de mercado, e o
> FipeZAP só existe para a cidade inteira. Por isso o projeto trabalha no nível **distrito + perfil de imóvel**: o
> Inside Airbnb fornece atributos e receita, e o IPTU-SP fornece um sinal relativo de custo por distrito. O FipeZAP
> daria só um fator único para o nível em reais, que não muda nenhum ranking; por isso não é usado nas modelagens.

> **Mudanças de escopo:** em 2026-08-14 o projeto passou do Rio de Janeiro para São Paulo, acompanhando os dados do
> Inside Airbnb. Em 2026-09-07 foram decididas as fontes de custo (IPTU-SP) e de risco (SSP-SP) e a unidade espacial
> comum, o **distrito** (96 em São Paulo).

## Como reproduzir

Na raiz do repositório, depois de instalar as dependências (`requirements.txt` ou `environment.yml`) e colocar os
dados brutos em `data/` (ver [`data/README.md`](data/README.md)):

1. `notebooks/aggregation.ipynb`: gera `data/processed/listings_aggregated.csv` e `distrito_features.csv`.
2. Modelagem do Vinicio Yusuke: `modelagem/yusuke/notebooks/modelagem.ipynb`, depois `dataset_crime_iptu_receita.ipynb`,
   `escolha_bairros.ipynb` e `microrregioes_centro.ipynb`.
3. Modelagem do Leonardo:
   ```bash
   python modelagem/leonardo/scripts/run_hedonic_model.py
   python modelagem/leonardo/scripts/run_investment_score.py
   ```
4. Testes: `pytest`.

## Estrutura do repositório

```
.
├── data/            # dados brutos, processados e externos (não versionados) + reference/ (versionado); ver data/README.md
├── notebooks/       # agregação, análise exploratória (espacial, imagens, textos) e análises iniciais
├── modelagem/       # modelagem da Fase 3, uma pasta por autor
│   ├── yusuke/      # simulador de receita e escolha de regiões por Pareto
│   └── leonardo/    # modelo hedônico de receita e score de investimento
├── src/             # código reutilizável e testado (padronização de bairros, coleta de fotos, Street View, imagens)
├── scripts/         # scripts reproduzíveis (população, sensibilidade do crime, coleta de imagens)
├── tests/           # testes de src/ (os da modelagem ficam em modelagem/)
├── docs/            # dicionário de dados, textos das análises, cronograma
├── obsidian-vault/  # base de conhecimento do grupo: fontes, metodologia, decisões, reuniões
├── outputs/         # figuras e tabelas usadas no relatório e nos slides
└── README.md
```

## Ferramentas

- Python: pandas, geopandas
- PySAL (`libpysal`, `esda`, `splot`, `spreg`): pesos espaciais, Moran/LISA, Getis-Ord, regressão espacial
- scikit-learn: modelagem
- DEAP: ordenação não dominada (Pareto)
- seaborn e matplotlib: visualização

## Situação

A Fase 1 (agregação), a análise exploratória da Fase 2 e as duas modelagens da Fase 3 estão feitas e foram rodadas
nos dados reais. Ver [`docs/TIMELINE.md`](docs/TIMELINE.md) para o plano e o andamento, e
[`docs/notes/aggregation-open-items.md`](docs/notes/aggregation-open-items.md) para o que ainda está em aberto.

## Observações

- Antes de atualizar os dados, confirme a disponibilidade e o formato atuais de cada fonte (IPTU-SP/GeoSampa,
  SSP-SP, Inside Airbnb, IBGE), porque cobertura e formatos mudam.
- Confira os termos de uso de qualquer portal de anúncios antes de fazer coleta automatizada.
