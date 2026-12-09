# Modelagem: Yusuke Hayashibara

**Pergunta:** quanto uma casa renderia no Airbnb em São Paulo, e em que parte da cidade vale mais a pena ter
um Airbnb.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `modelo.py` | Funções reutilizáveis e o simulador `avaliar_casa` |
| `notebooks/modelagem.ipynb` | Treino e validação dos passos A, C e D; salva `data/processed/modelo/modelo.joblib` |
| `notebooks/dataset_crime_iptu_receita.ipynb` | Tabela por distrito com IPTU (mediana e picos do venal/m²), crime e receita |
| `notebooks/escolha_bairros.ipynb` | Ordenação não dominada (Pareto) dos distritos |
| `notebooks/microrregioes_centro.ipynb` | Grade de 400 m em República, Sé, Liberdade e Bela Vista, com Pareto por célula |

## Simulador (passos A, C e D)

O usuário informa os atributos da casa, as comodidades e o endereço. Só entram coisas que o dono sabe informar:
nada de avaliações, notas, histórico do anfitrião ou mínimo de noites.

- **[A] Diária:** gradient boosting quantílico do log-preço (q10, q50, q90), com 63 variáveis (imóvel, comodidades,
  latitude/longitude e preço médio dos vizinhos de outros anfitriões). Validação agrupada por anfitrião e intervalo
  calibrado por regressão quantílica conformal.
- **[B] Foto (retirado):** o ajuste do resíduo pelo embedding CLIP da capa piorou o erro mediano (18,2% → 18,7%) e
  foi tirado do simulador e do notebook. O resultado fica registrado na §3 do `modelagem.ipynb`; os estudos de
  imagem ficam em `notebooks/imageAnalysis/`.
- **[C] Ocupação:** não é prevista pelos atributos. Vem da distribuição de anúncios maduros do mesmo distrito ×
  perfil, encolhida para tipologia × perfil e para o perfil.
- **[D] Receita:** diária × ocupação por Monte Carlo, com faixa de 80%.
- **E se a casa estivesse em outro distrito:** a mesma casa avaliada nos 96 distritos (diária, ocupação, receita e
  risco de não engrenar), sem score nem pesos.

Havia um passo **[E] Investimento** (custo pelo venal/m² × fator venal→mercado do FipeZAP, depois yield bruto). Ele
foi retirado em 2026-12-09: o fator era um número único e aproximado para a cidade (≈ 4,63, a partir de um valor de
R$/m² do FipeZAP não confirmado). O custo continua no projeto, mas só na escolha de onde investir, pelo venal/m²
direto.

## Onde investir

- `escolha_bairros`: ordenação não dominada (DEAP) por diária, ocupação, venal/m² e crime violento. Não há pesos
  entre os objetivos.
- `microrregioes_centro`: dentro dos 4 distritos escolhidos, diária prevista de um imóvel padrão e chance de o
  anúncio engrenar por célula de 400 m, de novo com Pareto.

## Ordem de execução

1. `notebooks/aggregation.ipynb` (raiz do projeto) gera os dados processados.
2. `notebooks/modelagem.ipynb` gera o `modelo.joblib`.
3. `notebooks/dataset_crime_iptu_receita.ipynb`, depois `notebooks/escolha_bairros.ipynb`, depois
   `notebooks/microrregioes_centro.ipynb`.
