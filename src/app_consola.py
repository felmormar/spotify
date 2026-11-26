import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

import grafo


def tabla(filas):
    if not filas:
        print("  (sin resultados)")
        return
    cols = [c for c in filas[0] if c != "id"]
    ancho = {c: max(len(c), *(len(str(f[c])) for f in filas)) for c in cols}
    print("  " + " | ".join(c.ljust(ancho[c]) for c in cols))
    print("  " + "-+-".join("-" * ancho[c] for c in cols))
    for f in filas:
        print("  " + " | ".join(str(f[c]).ljust(ancho[c]) for c in cols))


def elegir(G, etiqueta):
    while True:
        texto = input(f"{etiqueta}: ").strip()
        if not texto:
            return None
        res = grafo.buscar(G, texto)
        if not res:
            print("  No encontrado")
            continue
        for k, (_, d) in enumerate(res, 1):
            print(f"  {k}. {d['nombre']} (popularidad {d['popularidad']})")
        op = input("  Número (Enter para buscar otra vez): ").strip()
        if op.isdigit() and 1 <= int(op) <= len(res):
            return res[int(op) - 1][0]


def main():
    print("Cargando grafo, un momento...")
    G = grafo.cargar_grafo()
    idx = grafo.indice_generos(G)
    print(f"{G.number_of_nodes():,} artistas · {G.number_of_edges():,} colaboraciones")

    while True:
        print("\n=== Recomendador de artistas ===")
        print("1. Recomendar artistas parecidos a uno")
        print("2. Top artistas de un género")
        print("3. Artistas más conectados")
        print("4. Camino entre dos artistas")
        print("0. Salir")
        op = input("Opción: ").strip()

        if op == "1":
            a = elegir(G, "Artista")
            if a:
                print("  Géneros:", ", ".join(sorted(G.nodes[a]["generos"])) or "sin información")
                tabla(grafo.recomendar(G, idx, a, 10))

        elif op == "2":
            g = input("Género (ej. pop, rock, reggaeton): ").strip().lower()
            if g not in idx:
                parecidos = sorted((x for x in idx if g in x), key=lambda x: -len(idx[x]))[:10]
                print("  No existe. Parecidos:", ", ".join(parecidos) or "ninguno")
                continue
            crit = input("Ordenar por (1) popularidad  (2) seguidores: ").strip()
            tabla(grafo.top_por_genero(G, idx, g, 15,
                                       "seguidores" if crit == "2" else "popularidad"))

        elif op == "3":
            tabla(grafo.mas_conectados(G, 15))

        elif op == "4":
            a = elegir(G, "Artista de origen")
            b = elegir(G, "Artista de destino") if a else None
            if a and b:
                ruta = grafo.camino(G, a, b)
                if ruta:
                    print("  " + " -> ".join(ruta))
                    print(f"  {len(ruta) - 1} saltos de separación")
                else:
                    print("  No hay conexión entre ellos en este grafo")

        elif op == "0":
            break


if __name__ == "__main__":
    main()