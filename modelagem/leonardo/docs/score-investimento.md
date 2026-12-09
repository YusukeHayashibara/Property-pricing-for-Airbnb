# Score composto de investimento (Fase 3)

Código: `modelagem/leonardo/score.py` (testes em `modelagem/leonardo/tests/test_score.py`). Execução: `modelagem/leonardo/notebooks/score_investimento.ipynb`
(análise, mapas e figuras) ou `python modelagem/leonardo/scripts/run_investment_score.py` (só tabelas). Pré-requisito:
as predições de `modelagem/leonardo/docs/modelagem-hedonica.md`. Este documento descreve o desenho; os números saem de
`outputs/score/`.

## O que o score é (e o que não é)

Um **índice relativo** por célula **distrito × perfil**, normalizado **dentro de cada perfil**.
**Não é um ROI em reais** e **não compara perfis entre si**:

- o IPTU é valor fiscal (abaixo do mercado) e a área do imóvel não é observada, então não há custo em
  reais por perfil;
- o FipeZAP só tem série da cidade inteira. Um fator único por cidade multiplica todos os custos do mesmo
  jeito e **não muda nenhum ranking** dentro do perfil (muda só o nível em R$).

Perfil = tipo de quarto × capacidade (`1-2`, `3-4`, `5+` hóspedes). Por padrão só `Entire home/apt`
(o produto que se compra para operar); `--room-types` / `ROOM_TYPES` muda.

## Componentes

Cada componente é normalizado em [0, 1] por **percentil dentro do perfil** (alternativa `minmax` com
winsorização em p5–p95):

| Componente | Definição | Sentido |
|---|---|---|
| `retorno` | `log(receita esperada média da célula) − log(IPTU venal por m² do distrito)` | maior = melhor |
| `turismo` | `log(1 + densidade de POIs por km²)` (OSM) | maior = melhor |
| `risco` | `log(1 + crime)`; padrão `crime_total_100k` | menor = melhor (entra como penalidade) |

```
score = 100 × (w_retorno × r + w_turismo × t + w_risco × k)      k = normalização de −risco
```

A receita esperada da célula é a **média das predições fora da dobra** dos anúncios da célula
(inclui inativos e anúncios sem preço, que têm predição). Padrão dos pesos: **0,50 / 0,25 / 0,25**
(pressuposto a ratificar; ver "Decisões provisórias").

**Elegibilidade.** A célula entra se tiver `n_anuncios ≥ MIN_CELL_N` (padrão 20), receita esperada > 0,
IPTU > 0, crime e POI. Células fora aparecem em `celulas_distrito_perfil.csv` com `motivo_exclusao`.
Perfis com menos de 5 células elegíveis ficam sem score.

## Incerteza e estabilidade

1. **Bootstrap** (300 reamostragens): anúncios reamostrados dentro de cada célula; só a receita esperada
   varia (turismo e risco são constantes do distrito). Dá `score_p05/p50/p95`, `rank_p05/p95` e
   `prob_top10_bootstrap`.
2. **Pesos aleatórios** (Monte Carlo, 2.000 sorteios Dirichlet(1,1,1)): `freq_top10_pesos` e, por perfil,
   Spearman e sobreposição do top-10 com o ranking base (`sensibilidade_pesos_perfil.csv`).
3. **Cenários** (`sensibilidade_cenarios.csv`): uma escolha em aberto muda por vez.

| Cenário | O que muda |
|---|---|
| `crime_patrimonial`, `crime_violento` | cesta de crime |
| `crime_por_km2` | denominador do crime (área em vez de habitantes) |
| `sem_crime_imputado` | remove distritos cujo crime foi imputado do vizinho |
| `sem_distritos_sem_poi` | remove distritos com 0 POIs no OSM (podem ser dado faltante) |
| `celula_min_10`, `celula_min_30` | tamanho mínimo da célula |
| `normalizacao_minmax` | normalização |
| `pesos_iguais`, `retorno_dominante`, `risco_dominante`, `sem_risco` | pesos alternativos |

Uma célula é **`estavel`** quando está no top 10 do perfil em ≥ 50% dos bootstraps, ≥ 80% dos sorteios de
pesos e ≥ 80% dos cenários. É a lista que o relatório pode defender. Alertas que devem acompanhar qualquer
citação: `alerta_amostra` (n < 30), `crime_imputado`, `poi_zero`.

## Decisões provisórias (a ratificar pelo time)

O código foi feito para rodar com estes padrões e medir o quanto cada um importa. Nenhum foi
"decidido" pelo time ainda; os cenários acima mostram se a escolha muda a conclusão.

| Tema | Padrão usado | Por quê / como conferir |
|---|---|---|
| Pesos | 0,50 / 0,25 / 0,25 | Pressuposto. Monte Carlo + cenários de pesos. |
| Cesta de crime | total | A janela de tempo não importa (ρ ≥ 0,99); a cesta importa só entre patrimônio e pessoa (ρ = 0,69, `docs/crime-sensitivity.md`). Cenários `crime_patrimonial` e `crime_violento`. |
| Denominador | por 100 mil habitantes | Cenário `crime_por_km2`. |
| Distritos sem DP (20) | vizinho mais próximo (taxa herdada) | Cenário `sem_crime_imputado`. |
| FipeZAP | não aplicado ao score | Fator único por cidade não altera o ranking (ver acima). Só serviria para dar nível em R$. |
| Google Places | não integrado; OSM segue | Requer chave e cobrança; cenário `sem_distritos_sem_poi`. Declarar como limitação. |
| Pergunta | "quais **regiões e perfis** maximizam o retorno", usando a receita das operações existentes como evidência | O dado não traz atributos de imóveis à venda, então o score não ranqueia imóveis específicos. |
| Street View e fotos | análise complementar (piloto de 294 capas e 200 anúncios), fora do score | Não cobre o universo e não há como ligá-la ao custo. |

## Como rodar

```bash
python modelagem/leonardo/scripts/run_investment_score.py
python modelagem/leonardo/scripts/run_investment_score.py --weights 0.4 0.3 0.3 --risk-col crime_patrimonial_100k
python modelagem/leonardo/scripts/run_investment_score.py --room-types "Entire home/apt" "Private room" --min-cell-n 30
pytest modelagem/leonardo/tests/test_score.py
```

Pesos na ordem `retorno turismo risco` (normalizados para somar 1).

## Limitações

1. Receita estimada, não observada (ver `modelagem/leonardo/docs/modelagem-hedonica.md`).
2. Retorno relativo, sem comparação entre perfis e sem ROI em reais.
3. POI do OSM (viés central, 6 distritos com 0).
4. Crime imputado em 20 distritos; entra como penalidade por decisão de negócio.
5. O distrito é uma unidade grosseira (a maior parte da variância está dentro dele): por isso os intervalos.
6. Pesos são decisão do time: leia o ranking junto com a sensibilidade.
