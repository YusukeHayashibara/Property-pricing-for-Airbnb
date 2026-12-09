# Glossário

**AISP** — Área Integrada de Segurança Pública. Unidade usada pelo ISP para publicar estatísticas de crime no Rio.
A SSP-SP, de São Paulo, publica por **DP**.

**ITBI** — Imposto sobre Transmissão de Bens Imóveis. Os registros dão preços de transação georreferenciados. Não
é usado em São Paulo; a fonte de custo é o **IPTU-SP** (veja [[ITBI]]).

**Distrito** — São Paulo tem 96. É a unidade espacial comum do projeto; toda fonte é normalizada para uma chave
`distrito` ([[09 - Spatial Aggregation]]).

**DP** — Delegacia de Polícia. A SSP-SP publica as ocorrências por DP; 94 DPs atendem 96 distritos, e as áreas não
se encaixam umas nas outras.

**Correspondência (crosswalk) DP → distrito** — tabela revisada que atribui cada DP a um distrito,
`data/reference/dp_distrito_crosswalk.csv`.

**IPTU** — Imposto Predial e Territorial Urbano. O cadastro municipal é a fonte de custo do projeto; os valores
são fiscais (venais), não preços de mercado.

**Venal/m²** — valor venal do IPTU por metro quadrado. É o custo usado nas modelagens, na mediana ou nos picos do
distrito.

**Distrito bimodal (picos)** — distrito em que a distribuição do venal/m² tem dois picos (modo baixo e alto), em
geral porque mistura áreas de padrão diferente. São 20 de 96 (`iptu_multimodal`).

**Fator venal → mercado** — multiplicador único que levaria o venal/m² ao nível de preço de mercado do FipeZAP.
Foi usado no antigo passo [E] do simulador (≈ 4,63) e retirado em 2026-12-09.

**Moran's I / LISA / G\*** — autocorrelação espacial global, sua versão local (agrupamentos HH, LL, HL, LH) e
pontos quentes de Getis-Ord. Usados em `notebooks/eda_espacial.ipynb`.

**FDR** — taxa de falsas descobertas, correção para os muitos testes locais feitos ao mesmo tempo.

**η² (eta ao quadrado)** — fração da variância explicada por um agrupamento, aqui o distrito (≈ 4% da receita
dos anúncios).

**Anúncio maduro e ativo** — maduro: primeira avaliação há pelo menos 12 meses (senão a janela de 365 dias está
truncada); ativo: pelo menos uma avaliação nos últimos 12 meses. É a base da ocupação e da escolha de distritos
(≥ 30 por distrito).

**Simulador A–D** — o produto: [A] diária, [B] foto (fora do modelo), [C] ocupação, [D] receita
(`modelagem/yusuke/modelo.py`). O passo [E] (custo e yield) foi retirado em 2026-12-09.

**Ordenação não dominada / frente de Pareto** — um distrito (ou célula) domina outro se é pelo menos tão bom em
todos os objetivos e melhor em algum. A frente 1 reúne os que ninguém domina. Não precisa de pesos entre os
objetivos.

**Microrregião (célula)** — quadrado de 400 m na grade de República, Sé, Liberdade e Bela Vista
(`microrregioes_centro.ipynb`), identificado como C001, C002, ...

**Modelo hedônico** — modelo que explica o valor (aqui, a receita) pelos atributos do imóvel e da localização.

**Score de investimento** — índice composto por distrito × perfil (retorno, turismo e risco), normalizado dentro
de cada perfil (`modelagem/leonardo/score.py`).

**PySal** — Python Spatial Analysis Library, usada para estatística espacial (Moran/LISA).

**CLIP** — modelo que coloca imagem e texto no mesmo espaço; usado para descrever as fotos de capa e o Street
View.

> Acrescente termos conforme aparecerem e linke de volta com `[[07 - Glossary]]` de onde o termo é usado pela
> primeira vez.
