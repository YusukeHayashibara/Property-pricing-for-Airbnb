# Visão geral do projeto

Desenvolvido para **SSC0957 — Prática em Ciência de Dados II**.

## Pergunta

> Quais regiões e perfis de imóvel em São Paulo maximizam o retorno esperado de um Airbnb, depois de ajustar
> esse retorno pelo risco de crime e pela atratividade turística do entorno?

> #decision (2026-08-14): o escopo mudou do Rio de Janeiro para **São Paulo**, porque o export do Inside Airbnb
> que o grupo usa é de São Paulo (veja a EDA em [[Inside Airbnb]]). As fontes do Rio foram trocadas: custo pelo
> IPTU-SP ([[ITBI]]) e risco pela SSP-SP ([[ISP]]). Registro: [[05 - Methodology]].

> #decision (2026-09-07): fonte de custo = **IPTU-SP**, fonte de risco = **SSP-SP**, unidade espacial comum =
> **distrito** (veja [[ITBI]], [[ISP]], [[09 - Spatial Aggregation]]).

## Produto

> #decision (2026-11-26): **produto definido.** O usuário informa os atributos da casa (quartos, comodidades,
> endereço) e recebe quanto ela renderia no Airbnb: diária, ocupação e receita anual, com faixa de incerteza. A
> proposta inicial também usava a **foto** da casa.

> #decision (2026-12-08): a foto **saiu do simulador**. O ajuste pelo embedding CLIP da capa piorou o erro
> mediano da diária (de 18,2% para 18,7%). As análises de foto, Street View e avaliações continuam como
> estudo complementar (`notebooks/imageAnalysis/`).

> #decision (2026-12-09): o passo de **custo em reais e yield** ([E]) saiu do simulador. Ele dependia de um fator
> venal → mercado único e aproximado, tirado do FipeZAP. O simulador termina na receita.

Junto com o simulador, o projeto responde **onde investir**: a escolha de distritos e de microrregiões do centro
por ordenação não dominada (Pareto), sem pesos entre os objetivos. Detalhes em [[05 - Methodology]].

Isso encerra a discussão de "possível mudança de foco" aberta em 2026-08-14 (trocar "qual imóvel comprar" por
"qual anúncio rende mais", com Street View). O produto ficou no meio: parte dos atributos que o dono conhece,
sem depender de dados de transação, e a imagem ficou como estudo à parte.

## Enquadramento

Otimização espacial multicritério, seguindo a cadeia causal:

```
custo → receita do Airbnb → atratividade turística → risco de crime → onde investir
```

Há duas modelagens independentes, cada uma na pasta do autor (`../modelagem/README.md`):

- **Yusuke (`modelagem/yusuke/`):** simulador por casa (passos A a D) e escolha de distritos e microrregiões por
  Pareto.
- **Leonardo (`modelagem/leonardo/`):** modelo hedônico de receita em dois estágios e score composto por
  distrito × perfil.

#open-question (2026-12-08): qual das duas é a linha principal do relatório e como elas se combinam.

## Por que "região + perfil" e não o imóvel à venda

O IPTU-SP descreve o cadastro inteiro (3,8 milhões de imóveis) com valores fiscais, sem preço de transação nem
anúncio de venda. Por isso o custo entra como venal/m² do distrito (e do tipo de imóvel), e os atributos vêm do
Inside Airbnb. O simulador estima quanto **uma casa com esses atributos** renderia naquele lugar, não ranqueia
imóveis à venda.

Veja [[05 - Methodology]] para o pipeline completo e [[08 - References & Literature]] para leituras.

## Links

- README do repositório: `../README.md`
- Fontes: [[Inside Airbnb]], [[ITBI]], [[ISP]], [[FipeZAP]], [[Google Places - TripAdvisor]]
- Cronograma: [[04 - Timeline & Milestones]]
