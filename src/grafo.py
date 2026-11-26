import csv
import random
from collections import defaultdict
from pathlib import Path

import networkx as nx

RAIZ = Path(__file__).resolve().parent.parent
PROC = RAIZ / "procesados"


def cargar_grafo():
    G = nx.Graph()
    with open(PROC / "artistas.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            generos = {g.strip() for g in r["generos"].split(",") if g.strip()}
            G.add_node(r["id"], nombre=r["nombre"],
                       popularidad=int(r["popularidad"]),
                       seguidores=int(r["seguidores"]), generos=generos)
    with open(PROC / "colaboraciones.csv", encoding="utf-8", newline="") as f:
        lector = csv.reader(f)
        next(lector)
        G.add_weighted_edges_from((a, b, int(p)) for a, b, p in lector)
    return G


def indice_generos(G):
    idx = defaultdict(list)
    for n, d in G.nodes(data=True):
        for g in d["generos"]:
            idx[g].append(n)
    return dict(idx)


def buscar(G, texto, n=10):
    texto = texto.lower()
    res = [(i, d) for i, d in G.nodes(data=True) if texto in d["nombre"].lower()]
    res.sort(key=lambda x: -x[1]["popularidad"])
    return res[:n]


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def recomendar(G, idx, artista_id, n=10):
    """50% colaboraciones (1 y 2 saltos) + 40% géneros (Jaccard) + 10% popularidad."""
    g0 = G.nodes[artista_id]["generos"]
    vecinos = G[artista_id]

    colab = defaultdict(float)
    via = {}
    for v, d1 in vecinos.items():
        colab[v] += 2 * d1["weight"]
        via[v] = "colabora directamente"
        for w, d2 in G[v].items():
            if w != artista_id and w not in vecinos:
                colab[w] += min(d1["weight"], d2["weight"])
                via.setdefault(w, f"conectado a través de {G.nodes[v]['nombre']}")

    candidatos = set(colab)
    for g in g0:
        candidatos.update(idx.get(g, []))
    candidatos.discard(artista_id)

    filas = []
    for c in candidatos:
        d = G.nodes[c]
        s_col = 1 - 1 / (1 + colab.get(c, 0))
        s_gen = jaccard(g0, d["generos"])
        score = 0.5 * s_col + 0.4 * s_gen + 0.1 * d["popularidad"] / 100

        motivo = []
        if c in via:
            motivo.append(via[c])
        comunes = sorted(g0 & d["generos"])[:3]
        if comunes:
            motivo.append("géneros en común: " + ", ".join(comunes))

        filas.append({"id": c, "Artista": d["nombre"], "Popularidad": d["popularidad"],
                      "Seguidores": d["seguidores"], "Puntuación": round(score, 3),
                      "Motivo": " · ".join(motivo)})

    filas.sort(key=lambda f: -f["Puntuación"])
    return filas[:n]


def top_por_genero(G, idx, genero, n=10, criterio="popularidad"):
    ids = sorted(idx.get(genero, []), key=lambda i: -G.nodes[i][criterio])[:n]
    return [{"id": i, "Artista": G.nodes[i]["nombre"],
             "Popularidad": G.nodes[i]["popularidad"],
             "Seguidores": G.nodes[i]["seguidores"]} for i in ids]


def mas_conectados(G, n=10):
    grados = sorted(G.degree(weight="weight"), key=lambda x: -x[1])[:n]
    return [{"id": i, "Artista": G.nodes[i]["nombre"], "Colaboraciones": g,
             "Artistas distintos": G.degree(i)} for i, g in grados]


def camino_ids(G, a, b):
    try:
        return nx.shortest_path(G, a, b)
    except nx.NetworkXNoPath:
        return None


def camino(G, a, b):
    ruta = camino_ids(G, a, b)
    return [G.nodes[i]["nombre"] for i in ruta] if ruta else None


def vecindario(G, artista_id, maximo=25):
    """Subgrafo con el artista y sus colaboradores más frecuentes."""
    vecinos = sorted(G[artista_id].items(), key=lambda x: -x[1]["weight"])[:maximo]
    ids = [artista_id] + [v for v, _ in vecinos]
    nodos = [{"id": i, "label": G.nodes[i]["nombre"], "pop": G.nodes[i]["popularidad"]}
             for i in ids]
    aristas = [{"from": a, "to": b, "value": d["weight"]}
               for a, b, d in G.subgraph(ids).edges(data=True)]
    return {"nodos": nodos, "aristas": aristas, "centro": artista_id}


# ---------------- Algoritmos de análisis ----------------

def pagerank(G, alfa=0.85, iteraciones=50, tol=1e-9):
    """PageRank ponderado por iteración de potencia (grafo no dirigido)."""
    n = G.number_of_nodes()
    pr = {v: 1.0 / n for v in G}
    fuerza = {v: G.degree(v, weight="weight") for v in G}
    for _ in range(iteraciones):
        colgantes = sum(pr[v] for v in G if fuerza[v] == 0)
        base = (1 - alfa) / n + alfa * colgantes / n
        nuevo = {}
        for v in G:
            s = 0.0
            for u, d in G[v].items():
                s += pr[u] * d["weight"] / fuerza[u]
            nuevo[v] = base + alfa * s
        error = sum(abs(nuevo[v] - pr[v]) for v in G)
        pr = nuevo
        if error < tol:
            break
    return pr


def comunidades(G):
    """Louvain sobre los artistas que tienen al menos una colaboración."""
    H = G.subgraph([v for v in G if G.degree(v) > 0]).copy()
    partes = nx.community.louvain_communities(H, weight="weight", seed=42)
    return sorted(partes, key=len, reverse=True)


def metricas(G, muestras=30, semilla=42):
    rnd = random.Random(semilla)
    conectados = [v for v in G if G.degree(v) > 0]
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    gig = comps[0]
    gigante = G.subgraph(gig)

    ecc, medias = [], []
    for s in rnd.sample(sorted(gig), min(muestras, len(gig))):
        dist = nx.single_source_shortest_path_length(gigante, s)
        ecc.append(max(dist.values()))
        medias.append(sum(dist.values()) / max(len(dist) - 1, 1))

    muestra = rnd.sample(conectados, min(2000, len(conectados)))
    rangos = [(1, 1, "1"), (2, 2, "2"), (3, 4, "3-4"), (5, 9, "5-9"),
              (10, 19, "10-19"), (20, 49, "20-49"), (50, 10**9, "50+")]
    return {
        "artistas": G.number_of_nodes(),
        "colaboraciones": G.number_of_edges(),
        "aislados": G.number_of_nodes() - len(conectados),
        "densidad": nx.density(G),
        "grado_medio": 2 * G.number_of_edges() / max(len(conectados), 1),
        "componentes": sum(1 for c in comps if len(c) > 1),
        "gigante": len(gig),
        "clustering": nx.average_clustering(G, nodes=muestra),
        "diametro_estimado": max(ecc),
        "distancia_media": sum(medias) / len(medias),
        "histograma": [{"rango": r, "artistas": sum(1 for v in conectados
                                                    if lo <= G.degree(v) <= hi)}
                       for lo, hi, r in rangos],
    }