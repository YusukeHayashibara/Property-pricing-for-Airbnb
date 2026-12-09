# Modelagem: Leonardo Runho

**Pergunta:** qual a receita esperada de um anúncio e em quais distritos vale mais investir, para cada perfil de
imóvel.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `hedonic.py` | Modelo hedônico de receita esperada em dois estágios: P(ativo) × E[receita \| ativo] |
| `score.py` | Score composto de investimento por distrito × perfil (retorno, turismo, risco), com bootstrap, Monte Carlo de pesos e cenários |
| `notebooks/modelagem_hedonica.ipynb` | Análise e figuras do modelo hedônico |
| `notebooks/score_investimento.ipynb` | Análise, mapas e figuras do score |
| `scripts/run_hedonic_model.py` | Roda o modelo e salva predições fora da dobra e tabelas em `outputs/modelagem/` |
| `scripts/run_investment_score.py` | Roda o score e salva as tabelas em `outputs/score/` |
| `tests/` | Testes em dados sintéticos (`test_hedonic.py`, `test_score.py`, `synthetic.py`) |
| `docs/` | Desenho e leitura das saídas: `modelagem-hedonica.md`, `score-investimento.md`, `data-dictionary-modelagem.md` |

## Como rodar (na raiz do repositório)

```bash
python modelagem/leonardo/scripts/run_hedonic_model.py
python modelagem/leonardo/scripts/run_investment_score.py
pytest modelagem/leonardo/tests
```

Os detalhes do desenho (variáveis ex-ante, defasagem espacial sem vazamento, validação por anfitrião, pesos e
decisões provisórias do score) estão em `docs/`.
