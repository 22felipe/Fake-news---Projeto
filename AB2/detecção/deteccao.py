"""
Detecção de fake news com grafos de texto + Algoritmo Genético (FAKE.BR CORPUS).

Pipeline:
  1. Carrega textos truncados (size_normalized_texts) -> evita viés de tamanho.
  2. Cada notícia vira um grafo de palavras (word_frame, stopwords: configurações).
  3. Extrai medidas de redes complexas (cache em disco por configuração).
  4. AG evolui: [config do grafo | pesos das medidas | bias]; fitness = F1 (classe fake) na validação.
  5. Compara com baselines (LR, SVM, RF) nas mesmas medidas e mesmos splits.
  6. Teste final só uma vez, no conjunto de teste.

Uso:
  python deteccao.py --corpus ./Fake.br-Corpus-master --n 400 --seeds 3     # teste rápido
  python deteccao.py --corpus ./Fake.br-Corpus-master --n 3600 --seeds 10   # completo
"""
import argparse, os, re, random, itertools
from multiprocessing import Pool

import numpy as np
import networkx as nx
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier

STOP = set("""a o as os um uma uns umas de do da dos das em no na nos nas por para com sem sobre
e ou mas que se como ao aos à às pelo pela pelos pelas é foi são ser era há já também mais muito
seu sua seus suas ele ela eles elas isso isto esse essa este esta não nem entre até""".split())

# espaço de configurações do grafo (genes categóricos do AG)
FRAMES = [1, 2, 3]
STOPS = [False, True]
CONFIGS = list(itertools.product(FRAMES, STOPS))
MEDIDAS = ["betw", "close", "eigen", "pagerank", "clust", "transit", "density",
           "assort", "grau_medio", "grau_max", "n_nos_log", "n_arestas_log"]


# ---------- grafo + medidas ----------
def tokenizar(txt, stop):
    toks = re.findall(r"\w+", txt.lower())
    return [t for t in toks if t not in STOP] if stop else toks


def texto_para_grafo(tokens, word_frame):
    G = nx.Graph()
    for i, t in enumerate(tokens):
        for j in range(1, word_frame + 1):
            if i + j < len(tokens) and tokens[i + j] != t:
                G.add_edge(t, tokens[i + j])
    return G


def medidas(G):
    n = G.number_of_nodes()
    if n < 3:
        return [0.0] * len(MEDIDAS)
    try:
        eig = np.mean(list(nx.eigenvector_centrality_numpy(G).values()))
    except Exception:
        eig = 0.0
    ass = nx.degree_assortativity_coefficient(G)
    deg = [d for _, d in G.degree()]
    return [np.mean(list(nx.betweenness_centrality(G).values())),
            np.mean(list(nx.closeness_centrality(G).values())),
            eig,
            np.mean(list(nx.pagerank(G, max_iter=500).values())),
            nx.average_clustering(G), nx.transitivity(G), nx.density(G),
            0.0 if np.isnan(ass) else ass,
            np.mean(deg), max(deg), np.log1p(n), np.log1p(G.number_of_edges())]


def _feat(args):
    txt, frame, stop = args
    return medidas(texto_para_grafo(tokenizar(txt, stop), frame))


def carregar(corpus, n):
    textos, y = [], []
    normalized = os.path.join(corpus, "size_normalized_texts")

    for lab, pasta in [(1, "fake"), (0, "true")]:   # 1 = fake (classe positiva)
        d = os.path.join(normalized, pasta)
        if not os.path.isdir(d):
            d = os.path.join(corpus, "full_texts", pasta)

        arqs = sorted(os.listdir(d), key=lambda s: int(s.split(".")[0]))[:n]
        for a in arqs:
            with open(os.path.join(d, a), encoding="utf-8", errors="ignore") as f:
                textos.append(f.read()); y.append(lab)

    # Se o download trouxe apenas full_texts, aplica a normalizacao por tamanho
    # entre pares com o mesmo nome, truncando o texto mais longo em palavras.
    if not os.path.isdir(normalized):
        fake_root = os.path.join(corpus, "full_texts", "fake")
        true_root = os.path.join(corpus, "full_texts", "true")
        nomes = sorted(
            set(os.path.splitext(a)[0] for a in os.listdir(fake_root))
            & set(os.path.splitext(a)[0] for a in os.listdir(true_root)),
            key=int
        )[:n]
        textos, y = [], []
        for nome in nomes:
            pares = []
            for lab, pasta in [(1, fake_root), (0, true_root)]:
                caminho = os.path.join(pasta, nome + ".txt")
                with open(caminho, encoding="utf-8", errors="ignore") as f:
                    pares.append((lab, re.findall(r"\w+", f.read(), flags=re.UNICODE)))
            tamanho = min(len(pares[0][1]), len(pares[1][1]))
            textos.append(" ".join(pares[0][1][:tamanho]))
            y.append(pares[0][0])
            textos.append(" ".join(pares[1][1][:tamanho]))
            y.append(pares[1][0])
    return textos, np.array(y)


def features_todas_configs(textos, cache):
    if os.path.exists(cache):
        return np.load(cache)
    F = []
    with Pool() as p:
        for frame, stop in CONFIGS:
            print(f"  extraindo medidas: word_frame={frame} stopwords={stop}", flush=True)
            F.append(np.array(p.map(_feat, [(t, frame, stop) for t in textos], chunksize=20)))
    F = np.stack(F)                      # (n_configs, n_docs, n_medidas)
    np.save(cache, F)
    return F


# ---------- Algoritmo Genético ----------
# indivíduo: [idx_config, w_1..w_k, bias]
def prever(ind, F, idx):
    cfg = int(ind[0]); w = np.array(ind[1:-1]); b = ind[-1]
    return ((F[cfg][idx] @ w + b) > 0).astype(int)


def fitness(ind, F, y, idx):
    return f1_score(y[idx], prever(ind, F, idx), pos_label=1, zero_division=0)


def novo_ind(k, rng):
    return [rng.randrange(len(CONFIGS))] + [rng.uniform(-1, 1) for _ in range(k + 1)]


def torneio(pop, fit, t, rng):
    return list(pop[max(rng.sample(range(len(pop)), t), key=lambda i: fit[i])])


def cruzamento(a, b, rng):
    p1, p2 = sorted(rng.sample(range(1, len(a)), 2))
    return a[:p1] + b[p1:p2] + a[p2:], b[:p1] + a[p1:p2] + b[p2:]


def mutacao(ind, pm, sigma, rng):
    for i in range(len(ind)):
        if rng.random() < pm:
            if i == 0:
                ind[0] = rng.randrange(len(CONFIGS))
            else:
                ind[i] += rng.gauss(0, sigma)
    return ind


def rodar_ag(F, y, idx_tr, idx_val, seed, pop=60, ger=40, cx=0.8, pm=0.15, sigma=0.3, tk=3, elite=2):
    rng = random.Random(seed)
    k = F.shape[2]
    P = [novo_ind(k, rng) for _ in range(pop)]
    for _ in range(ger):
        # fitness no TREINO guia a seleção; validação escolhe o melhor (evita overfit)
        fit = [fitness(i, F, y, idx_tr) for i in P]
        ordem = sorted(range(pop), key=lambda i: fit[i], reverse=True)
        nova = [list(P[i]) for i in ordem[:elite]]
        while len(nova) < pop:
            a, b = torneio(P, fit, tk, rng), torneio(P, fit, tk, rng)
            if rng.random() < cx:
                a, b = cruzamento(a, b, rng)
            nova += [mutacao(a, pm, sigma, rng), mutacao(b, pm, sigma, rng)]
        P = nova[:pop]
    # seleção final do melhor indivíduo pela validação
    return max(P, key=lambda i: fitness(i, F, y, idx_val))


# ---------- experimento ----------
def f1(y, p):
    return f1_score(y, p, pos_label=1, zero_division=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="/tmp/Fake.br-Corpus")
    ap.add_argument("--n", type=int, default=400, help="notícias por classe")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--cache", default=None)
    a = ap.parse_args()

    textos, y = carregar(a.corpus, a.n)
    cache = a.cache or os.path.abspath(f"medidas_n{a.n}.npy")
    F = features_todas_configs(textos, cache)
    # normaliza por configuração (ajusta no treino de cada split, ver abaixo)
    res = {"AG (grafos)": [], "LR": [], "SVM": [], "RF": []}
    cfg_escolhidas = []

    for s in range(a.seeds):
        idx = np.arange(len(y))
        i_tv, i_te = train_test_split(idx, test_size=0.2, stratify=y, random_state=s)
        i_tr, i_val = train_test_split(i_tv, test_size=0.2, stratify=y[i_tv], random_state=s)  # 64/16/20

        Fn = np.empty_like(F)
        for c in range(F.shape[0]):
            sc = StandardScaler().fit(F[c][i_tr])
            Fn[c] = sc.transform(F[c])

        ind = rodar_ag(Fn, y, i_tr, i_val, seed=s)
        res["AG (grafos)"].append(f1(y[i_te], prever(ind, Fn, i_te)))
        cfg_escolhidas.append(CONFIGS[int(ind[0])])

        # baselines justos: também escolhem a config do grafo pela validação
        for nome, mk in [("LR", lambda: LogisticRegression(max_iter=1000)),
                         ("SVM", lambda: SVC()),
                         ("RF", lambda: RandomForestClassifier(200, random_state=s, n_jobs=-1))]:
            melhor = max(range(len(CONFIGS)), key=lambda c: f1(
                y[i_val], mk().fit(Fn[c][i_tr], y[i_tr]).predict(Fn[c][i_val])))
            res[nome].append(f1(y[i_te], mk().fit(Fn[melhor][i_tr], y[i_tr]).predict(Fn[melhor][i_te])))
        print(f"seed {s}: " + " | ".join(f"{k}={v[-1]:.3f}" for k, v in res.items())
              + f" | config AG={cfg_escolhidas[-1]}", flush=True)

    print("\nF1 (classe fake) no teste — média ± desvio:")
    for k, v in res.items():
        print(f"  {k:12s} {np.mean(v):.3f} ± {np.std(v):.3f}")
    print("Configs escolhidas pelo AG:", cfg_escolhidas)


if __name__ == "__main__":
    main()