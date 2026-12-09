# Google Places / TripAdvisor → OSM

**Papel:** turismo

## O que forneceria

Pontos de interesse (POIs), sua localização e notas, para montar um sinal de **atratividade turística** por
região.

## Como usamos hoje

O Google Places **não foi integrado** (sem chave de API, que é paga em escala). No lugar dele, os POIs vêm do
**OpenStreetMap** (Overpass), agregados por distrito em `poi_*` (contagens por categoria) e `poidens_*`
(densidade por km²). Veja `docs/data-dictionary-aggregation.md`.

- Score (Leonardo): turismo = log(1 + densidade de POIs por km²) (`poidens_total`), peso 0,25. O cenário `sem_distritos_sem_poi`
  tira os distritos com 0 POI.
- Simulador (Yusuke): não usa POIs diretamente; a localização entra por latitude/longitude e pelo preço dos
  vizinhos.

## Limitações conhecidas

- O OSM tem viés para o centro; 6 distritos ficam com 0 POI (preenchidos com 0, podem ser dado faltante).
- A ausência do Google Places será declarada como limitação no relatório.
- TripAdvisor exigiria raspagem; não foi coletado (verificar termos de uso antes de qualquer coleta automática).

## Perguntas

- ~~Quem é dono da chave da API?~~ Sem chave; ficou o OSM.
- #open-question Quais categorias de POI contam como atratividade turística? Hoje o score usa o total
  (`poidens_total`), somando todas as categorias do OSM.

## Links

- [[ISP]]: combinado com turismo e crime no score
- [[05 - Methodology]]
