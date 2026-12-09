# Modelagem: Yusuke Hayashibara

**Pergunta:** quanto uma casa renderia no Airbnb em São Paulo, e em que parte da cidade vale mais a pena ter
um Airbnb.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `modelo.py` | Funções reutilizáveis e o simulador `avaliar_casa` |
| `notebooks/modelagem.ipynb` | Treino e validação dos passos A–E; salva `data/processed/modelo/modelo.joblib` |
| `notebooks/dataset_crime_iptu_receita.ipynb` | Tabela por distrito com IPTU (mediana e picos do venal/m²), crime e receita |
| `notebooks/escolha_bairros.ipynb` | Ordenação não dominada (Pareto) dos distritos |
| `notebooks/microrregioes_centro.ipynb` | Grade de 400 m em República, Sé, Liberdade e Bela Vista, com Pareto por célula |

## Simulador (passos A–E)

O usuário informa os atributos da casa, as comodidades e o endereço. Só entram coisas que o dono sabe informar:
nada de avaliações, notas, histórico do anfitrião ou mínimo de noites.

- **[A] Diária:** gradient boosting quantílico do log-preço (q10, q50, q90), com 63 variáveis (imóvel, comodidades,
  latitude/longitude e preço médio dos vizinhos de outros anfitriões). Validação agrupada por anfitrião e intervalo
  calibrado por regressão quantílica conformal.
- **[B] Foto:** ajuste do resíduo pelo embedding CLIP da capa. Não melhorou o erro, então ficou fora da última
  rodada do modelo.
- **[C] Ocupação:** não é prevista pelos atributos. Vem da distribuição de anúncios maduros do mesmo distrito ×
  perfil, encolhida para tipologia × perfil e para o perfil.
- **[D] Receita:** diária × ocupação por Monte Carlo, com faixa de 80%.
- **[E] Investimento:** custo pelo venal/m² do IPTU (distrito × tipo) × fator venal→mercado, depois yield bruto e
  comparação entre distritos.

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
