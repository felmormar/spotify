import json
import sys
from collections import Counter
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import grafo


def main():
    print("Cargando grafo...")
    G = grafo.cargar_grafo()

    print("Calculando PageRank...")
    pr = grafo.pagerank(G)

    print("Detectando comunidades con Louvain (puede tardar varios minutos)...")
    partes = grafo.comunidades(G)

    comunidad_de, info = {}, []
    for k, miembros in enumerate(partes):
        cont = Counter(g for v in miembros for g in G.nodes[v]["generos"])
        top = sorted(miembros, key=lambda v: -pr[v])[:5]
        info.append({"id": k, "tamano": len(miembros),
                     "generos": [g for g, _ in cont.most_common(3)],
                     "top": [G.nodes[v]["nombre"] for v in top]})
        for v in miembros:
            comunidad_de[v] = k

    print("Calculando métricas del grafo...")
    met = grafo.metricas(G)

    salida = {
        "pagerank": {v: round(pr[v], 8) for v in G if G.degree(v) > 0},
        "comunidad": comunidad_de,
        "comunidades": info,
        "metricas": met,
    }
    with open(grafo.PROC / "analisis.json", "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False)
    print(f"Listo: {len(info)} comunidades. Guardado en procesados/analisis.json")


if __name__ == "__main__":
    main()