# Inside Airbnb

**Papel:** receita

## O que fornece

Dados por anúncio: diária, bairro, ocupação e receita estimadas, e atributos do imóvel (quartos, tipo de quarto,
comodidades, avaliações, foto de capa etc.).

## Como usamos

Fonte principal da **receita** e dos atributos que o IPTU não tem. É a base da tabela de modelagem (uma linha por
anúncio, `listings_aggregated.csv`) e de tudo o que o simulador aprende: diária ([A]), ocupação ([C]) e receita
([D]). Veja [[01 - Project Overview]] e [[05 - Methodology]].

- Só entram no simulador variáveis que o dono sabe informar; avaliações, notas, histórico do anfitrião e mínimo de
  noites ficam de fora.
- A ocupação e a escolha de distritos usam só anúncios **maduros** (1ª avaliação há ≥ 12 meses) e **ativos**
  (≥ 1 avaliação em 12 meses).
- A distribuição da receita por distrito não tem dois picos em nenhum dos 54 distritos com ≥ 30 anúncios, por
  isso a receita entra pela mediana (`notebooks/initialAnalysis/distribuicao_receita_airbnb_bairro.ipynb`).
- As fotos de capa alimentaram os estudos de imagem (`notebooks/imageAnalysis/`); a foto saiu do simulador em
  2026-12-08.

## Resumo da EDA

Veja `notebooks/initialAnalysis/airbnb_analysis.ipynb`. Fatos principais do export em `data/raw/Airbnb/`:

- **42.354 anúncios**, um único snapshot, `last_scraped` 2026-06-14/15/16 (`source` = "city scrape").
- `calendar.csv` cobre os 12 meses seguintes à coleta (até 2027-06-15); `reviews.csv` começa em 2011-04-19.
- `price` vem como texto com moeda (`"$540.43"`) e precisa de limpeza; ≈ 1,2% dos anúncios não têm preço.
- 13 colunas estão totalmente vazias neste export (`host_since`, `license`, `instant_bookable`, `neighbourhood`,
  `host_verifications`, `calendar_updated` etc.).
- `Entire home/apt` é ≈ 86% dos anúncios; o preço cresce com `accommodates`/`bedrooms` e varia muito por bairro,
  como se espera num modelo hedônico.

## Limitações conhecidas

- Ocupação e receita estimadas (`estimated_occupancy_l365d`, `estimated_revenue_l365d`) são aproximações
  modeladas pelo Inside Airbnb, não dados de reserva. A receita é 0 para anúncios sem avaliação em 12 meses, o que
  motivou o modelo em dois estágios do Leonardo.
- Um único snapshot (2026-06): não há série temporal.
- A ocupação depende muito da operação do anfitrião, por isso a faixa de receita do simulador é larga.

## Perguntas

- ~~Diferença de escopo geográfico~~ #decision (2026-08-14): confirmado, o projeto passou do Rio para **São
  Paulo**, batendo com `neighbourhood_cleansed` e as coordenadas deste export.
- ~~Como juntar os anúncios às regiões de custo e risco?~~ #decision (2026-09-07): unidade comum = **distrito**;
  `neighbourhood_cleansed` nativo, validado por ponto no polígono (100% de concordância). Veja
  [[09 - Spatial Aggregation]].
- ~~Qual snapshot usar?~~ Um só, 2026-06-14/15/16.

## Links

- URL base: `INSIDE_AIRBNB_BASE_URL` em `../../.env.example`
- Dados brutos: `data/raw/Airbnb/{listings,calendar,reviews,neighbourhoods}.csv`
- Análise: `notebooks/initialAnalysis/airbnb_analysis.ipynb`
- [[05 - Methodology]]
