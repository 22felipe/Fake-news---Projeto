# Detecção de Fake News em Português com Grafos de Texto e Algoritmo Genético

## 1. Sobre o projeto

Este projeto investiga a utilização de grafos de texto e Computação Evolucionária na detecção automática de notícias falsas (*Fake News*) em português brasileiro.

A proposta consiste em representar cada notícia como um grafo de palavras, extrair medidas de redes complexas e utilizar um Algoritmo Genético (AG) para otimizar simultaneamente a configuração do grafo e os parâmetros de classificação.

O desempenho da abordagem proposta é comparado com três classificadores tradicionais: Regressão Logística, Máquina de Vetores de Suporte (SVM) e Random Forest.

O desenvolvimento utiliza o conjunto de dados FAKE.BR Corpus.

## 2. Base de dados

O projeto utiliza o **FAKE.BR Corpus**, composto por:

- 3.600 notícias falsas;
- 3.600 notícias verdadeiras;
- Total de 7.200 notícias em português brasileiro.

São utilizadas notícias com tamanho normalizado, reduzindo a possibilidade de o comprimento dos textos influenciar diretamente a classificação.

Repositório: https://github.com/roneysco/Fake.br-Corpus

A estrutura esperada da base de dados é:

```text
Fake.br-Corpus-master/
└── size_normalized_texts/
    ├── fake/
    └── true/
```

O programa também possui suporte à estrutura `full_texts`, realizando o truncamento dos textos de cada par de notícias para tamanhos comparáveis quando a versão normalizada não está disponível.

## 3. Metodologia

O processo de classificação é dividido em três etapas principais.

### 3.1. Construção dos grafos de texto

Cada notícia é convertida em um grafo não direcionado, no qual:

- Cada palavra distinta representa um nó.
- As arestas representam a proximidade entre palavras no texto.
- Laços (ligações de uma palavra com ela mesma) são descartados.

São avaliadas seis configurações, combinando duas possibilidades de tratamento de palavras funcionais com três tamanhos de janela:

| Janela de palavras | Stopwords |
|---|---|
| 1 | Mantidas |
| 1 | Removidas |
| 2 | Mantidas |
| 2 | Removidas |
| 3 | Mantidas |
| 3 | Removidas |

A remoção de stopwords utiliza uma lista de 65 palavras funcionais do português.

### 3.2. Extração de medidas de redes complexas

Após a construção dos grafos, são extraídas 12 medidas para representar suas propriedades estruturais:

1. Betweenness Centrality (centralidade de intermediação);
2. Closeness Centrality (centralidade de proximidade);
3. Eigenvector Centrality (centralidade de autovetor);
4. PageRank;
5. Average Clustering (agrupamento médio);
6. Transitivity (transitividade);
7. Density (densidade);
8. Assortativity (assortatividade de grau);
9. Grau médio;
10. Grau máximo;
11. Logaritmo do número de nós;
12. Logaritmo do número de arestas.

As medidas são padronizadas utilizando os dados de treinamento de cada divisão experimental.

### 3.3. Algoritmo Genético

O Algoritmo Genético busca otimizar a configuração do grafo e a classificação das notícias.

Cada indivíduo possui 14 genes:

- 1 gene que representa o índice da configuração do grafo;
- 12 genes que representam os pesos das medidas estruturais;
- 1 gene que representa o viés (*bias*) da classificação.

A classificação utiliza uma função linear sobre as medidas extraídas do grafo, seguida de um limiar de decisão.

A função de aptidão (*fitness*) é baseada no F1-score da classe positiva, correspondente às notícias falsas.

**Parâmetros utilizados no Algoritmo Genético:**

| Parâmetro | Valor |
|---|---|
| População | 60 indivíduos |
| Gerações | 40 |
| Seleção | Torneio de tamanho 3 |
| Cruzamento | Dois pontos |
| Probabilidade de cruzamento | 0,8 |
| Probabilidade de mutação | 0,15 por gene |
| Mutação dos pesos e viés | Gaussiana, desvio 0,3 |
| Mutação da configuração | Sorteio de uma nova configuração |
| Elitismo | 2 indivíduos |

Durante a evolução, o conjunto de treinamento orienta a seleção dos indivíduos, enquanto a validação é utilizada para escolher o melhor indivíduo ao final das gerações.

## 4. Protocolo experimental

Os experimentos utilizam dez sementes aleatórias, permitindo avaliar a estabilidade dos resultados.

Para cada semente, os dados são divididos de maneira estratificada:

| Conjunto | Proporção |
|---|---:|
| Treinamento | 64% |
| Validação | 16% |
| Teste | 20% |

O conjunto de teste é utilizado somente na avaliação final de cada execução.

Os classificadores tradicionais também avaliam as seis configurações de grafos e selecionam aquela que apresenta o melhor F1-score na validação.

São utilizados os seguintes métodos de comparação:

- Regressão Logística (LR);
- Support Vector Machine (SVM), com núcleo radial;
- Random Forest (RF), com 200 árvores.

## 5. Resultados experimentais

O experimento completo foi executado com 3.600 notícias de cada classe e dez sementes aleatórias.

**Comando utilizado:**

```bash
python deteccao.py --corpus ./Fake.br-Corpus-master --n 3600 --seeds 10
```

### 5.1. Comparação entre classificadores

Os resultados representam a média e o desvio-padrão do F1-score da classe falsa nas dez execuções.

| Classificador | F1 médio | Desvio padrão |
|---|---:|---:|
| Algoritmo Genético (grafos) | **0,691** | 0,012 |
| SVM | 0,684 | 0,010 |
| Random Forest | 0,639 | 0,016 |
| Regressão Logística | 0,639 | 0,009 |

O classificador baseado em grafos otimizado pelo Algoritmo Genético apresentou a maior média de F1-score entre os métodos avaliados.

### 5.2. Configuração selecionada pelo AG

Nas dez execuções, o Algoritmo Genético selecionou a mesma configuração:

| Parâmetro | Resultado |
|---|---|
| Janela de palavras | 3 |
| Remoção de stopwords | Sim |
| Frequência de seleção | 10/10 execuções |

A repetição dessa configuração indica consistência na escolha dos parâmetros durante os experimentos.

### 5.3. Análise dos resultados

O AG apresentou desempenho médio de 0,691, enquanto o SVM alcançou 0,684. A diferença entre os resultados foi de apenas 0,007, indicando desempenhos próximos.

Em relação à Regressão Logística e ao Random Forest, ambos com F1 médio de 0,639, o AG apresentou uma vantagem mais expressiva.

Os resultados sugerem que a otimização conjunta da estrutura dos grafos e dos pesos das medidas pode contribuir para melhorar a detecção de notícias falsas.

Entretanto, o desempenho obtido também evidencia limitações da utilização exclusiva de características estruturais, indicando oportunidades de melhoria com a integração de atributos linguísticos e semânticos.

## 6. Estrutura do projeto

```text
Fake-news---Projeto/
├── AB2/
│   └── detecção/
│       ├── .gitignore
│       └── deteccao.py
├── Detecção de Fake News em Português com Grafos...
└── README.md
```

- **`AB2/detecção/deteccao.py`**: implementação do processamento textual, construção dos grafos, extração das medidas, Algoritmo Genético e comparação entre classificadores.
- **`AB2/detecção/.gitignore`**: define os arquivos e diretórios que devem ser ignorados pelo Git.
- **Artigo em PDF**: documento que apresenta a fundamentação teórica, metodologia, experimentos e resultados obtidos no trabalho.
- **`README.md`**: documentação geral do projeto, contendo sua descrição, metodologia e instruções de execução.

## 7. Instalação e execução

### Pré-requisitos

- Python 3;
- FAKE.BR Corpus;
- Bibliotecas NumPy, NetworkX e Scikit-learn.

### Instalação das dependências

```bash
pip install numpy networkx scikit-learn
```

### Execução rápida

```bash
python deteccao.py --corpus ./Fake.br-Corpus-master --n 400 --seeds 3
```

### Execução completa

```bash
python deteccao.py --corpus ./Fake.br-Corpus-master --n 3600 --seeds 10
```

### Parâmetros disponíveis

| Parâmetro | Descrição |
|---|---|
| `--corpus` | Caminho para a base de dados |
| `--n` | Quantidade máxima de notícias por classe |
| `--seeds` | Quantidade de sementes experimentais |
| `--cache` | Caminho personalizado para o arquivo de cache |

## 8. Limitações

- A abordagem utiliza somente características estruturais dos grafos, sem integrar atributos linguísticos e semânticos.
- Os classificadores tradicionais utilizam parâmetros padrão, sem uma busca adicional de hiperparâmetros.
- Os experimentos utilizam apenas uma base de dados e um domínio.
- Não são utilizadas informações sobre a propagação das notícias em redes sociais.
- A diferença de desempenho entre AG e SVM ainda precisa ser investigada por meio de testes estatísticos.

## 9. Trabalhos futuros

Como possibilidades de continuidade da pesquisa, destacam-se:

- Combinar medidas de grafos com atributos linguísticos e avaliar a contribuição de cada grupo.
- Aplicar testes estatísticos, como o teste de Wilcoxon, para comparar os classificadores.
- Incluir novas medidas de redes complexas.
- Comparar o Algoritmo Genético com outras técnicas evolucionárias, como Evolução Diferencial.
- Avaliar a abordagem em outros corpora e domínios.

## 10. Referência do trabalho

**Detecção de Fake News em Português com Grafos de Texto e Algoritmo Genético.**

Trabalho desenvolvido por Felipe Gabriel Marques dos Santos, em dezembro de 2026.

Para detalhes sobre a fundamentação teórica, a metodologia completa, os resultados e as referências bibliográficas, consulte o artigo científico disponibilizado neste repositório.
