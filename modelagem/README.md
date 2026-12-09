# Modelagem (Fase 3)

Duas modelagens independentes, cada uma na pasta do seu autor. As duas partem dos mesmos dados
(`data/processed/listings_aggregated.csv` e `distrito_features.csv`, gerados por `notebooks/aggregation.ipynb`),
mas respondem perguntas diferentes.

| Pasta | Autor | Pergunta |
|---|---|---|
| [`yusuke/`](yusuke/) | Yusuke Hayashibara | Quanto uma casa específica renderia no Airbnb (diária, ocupação, receita e yield em R$), e onde investir por ordenação não dominada (Pareto), sem pesos |
| [`leonardo/`](leonardo/) | Leonardo Runho | Receita esperada por anúncio (modelo hedônico em dois estágios) e score composto de investimento por distrito × perfil, com análise de sensibilidade |

Módulos compartilhados com o resto do projeto (por exemplo `src/imagens.py`) continuam em `src/`.

## Como importar

Rode a partir da raiz do repositório (ou ponha a raiz no `sys.path`):

```python
from modelagem.yusuke import modelo as M
from modelagem.leonardo import hedonic as h, score as sc
```

Os testes de `modelagem/` entram no `pytest` e no CI junto com `tests/`.
