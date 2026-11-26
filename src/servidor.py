import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.append(str(Path(__file__).parent))
import grafo

WEB = Path(__file__).parent / "web"

print("Cargando grafo...")
G = grafo.cargar_grafo()
IDX = grafo.indice_generos(G)

ANALISIS = {}
ruta_an = grafo.PROC / "analisis.json"
if ruta_an.exists():
    ANALISIS = json.loads(ruta_an.read_text(encoding="utf-8"))
else:
    print("Aviso: no hay analisis.json (ejecuta python src/analisis.py para PageRank y comunidades)")

PR = ANALISIS.get("pagerank", {})
COM = ANALISIS.get("comunidad", {})
COMS = ANALISIS.get("comunidades", [])
RANKING = sorted(PR.items(), key=lambda x: -x[1])
PUESTO = {i: k + 1 for k, (i, _) in enumerate(RANKING)}


def existe(i):
    if i not in G:
        raise ValueError("Artista no encontrado")
    return i


def info_artista(i):
    d = G.nodes[existe(i)]
    c = COM.get(i)
    return {"id": i, "nombre": d["nombre"], "popularidad": d["popularidad"],
            "seguidores": d["seguidores"], "generos": sorted(d["generos"]),
            "colaboradores": G.degree(i), "puesto_pagerank": PUESTO.get(i),
            "comunidad": COMS[c] if c is not None else None}


def responder(ruta, q):
    def p(k, defecto=""):
        return q.get(k, [defecto])[0]

    if ruta == "/api/info":
        return {"artistas": G.number_of_nodes(), "colaboraciones": G.number_of_edges(),
                "metricas": ANALISIS.get("metricas")}

    if ruta == "/api/buscar":
        return [{"id": i, "nombre": d["nombre"], "popularidad": d["popularidad"],
                 "generos": ", ".join(sorted(d["generos"])[:2])}
                for i, d in grafo.buscar(G, p("q"), 8)]

    if ruta == "/api/artista":
        return info_artista(p("id"))

    if ruta == "/api/recomendar":
        return grafo.recomendar(G, IDX, existe(p("id")), int(p("n", "12")))

    if ruta == "/api/vecindario":
        return grafo.vecindario(G, existe(p("id")), int(p("n", "25")))

    if ruta == "/api/generos":
        texto = p("q").lower()
        cand = sorted(((x, len(v)) for x, v in IDX.items() if texto in x),
                      key=lambda t: -t[1])
        return [{"genero": x, "artistas": n} for x, n in cand[:24]]

    if ruta == "/api/top":
        genero = p("genero").lower()
        if genero not in IDX:
            raise ValueError("Ese género no existe, prueba con otro")
        return grafo.top_por_genero(G, IDX, genero, 15, p("criterio", "popularidad"))

    if ruta == "/api/influyentes":
        if p("metodo", "pagerank") == "pagerank" and PR:
            return [{"id": i, "Artista": G.nodes[i]["nombre"], "valor": round(v * 1e4, 2),
                     "detalle": f"{G.degree(i)} colaboradores"} for i, v in RANKING[:20]]
        return [{"id": r["id"], "Artista": r["Artista"], "valor": r["Colaboraciones"],
                 "detalle": f"{r['Artistas distintos']} artistas distintos"}
                for r in grafo.mas_conectados(G, 20)]

    if ruta == "/api/comunidades":
        return COMS[:30]

    if ruta == "/api/camino":
        a, b = existe(p("a")), existe(p("b"))
        ruta_ids = grafo.camino_ids(G, a, b)
        if ruta_ids is None:
            return {"ruta": None}
        return {
            "ruta": ruta_ids, "centro": None,
            "nodos": [{"id": i, "label": G.nodes[i]["nombre"], "pop": G.nodes[i]["popularidad"],
                       "destacado": k in (0, len(ruta_ids) - 1)}
                      for k, i in enumerate(ruta_ids)],
            "aristas": [{"from": ruta_ids[k], "to": ruta_ids[k + 1],
                         "value": G[ruta_ids[k]][ruta_ids[k + 1]]["weight"]}
                        for k in range(len(ruta_ids) - 1)],
        }

    raise ValueError("Ruta desconocida")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        codigo, tipo = 200, "application/json; charset=utf-8"
        try:
            if url.path.startswith("/api/"):
                datos = responder(url.path, parse_qs(url.query))
                cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
            elif url.path in ("/", "/index.html"):
                cuerpo = (WEB / "index.html").read_bytes()
                tipo = "text/html; charset=utf-8"
            else:
                codigo, tipo, cuerpo = 404, "text/plain", b"No encontrado"
        except Exception as e:
            codigo = 400
            cuerpo = json.dumps({"error": str(e)}, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    puerto = 8000
    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Handler)
    print(f"Listo. Abre http://localhost:{puerto}  (Ctrl+C para parar)")
    webbrowser.open(f"http://localhost:{puerto}")
    servidor.serve_forever()