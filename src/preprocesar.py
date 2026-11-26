import csv
from collections import defaultdict
from itertools import combinations
from pathlib import Path

DATOS = Path("datos")
SALIDA = Path("procesados")
SALIDA.mkdir(exist_ok=True)

MIN_POPULARIDAD = 40   # solo artistas con popularidad >= 40 (ajústalo)


def filas_insert(ruta):
    """Lee un .sql línea a línea y devuelve el contenido de cada fila
    (sin el paréntesis inicial ni el '),' o ');' final)."""
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            l = linea.strip()
            if l.startswith("(") and (l.endswith("),") or l.endswith(");")):
                yield l[1:-2]


# ---------- 1) Artistas ----------
# columnas: id, name, popularity, type, uri, totalfollowers, href, genres, lastsync
print("Leyendo artistas...")
artistas = {}
lector = csv.reader(filas_insert(DATOS / "spotify_artist.sql"),
                    quotechar="'", skipinitialspace=True)
for fila in lector:
    popularidad = int(fila[2])
    if popularidad >= MIN_POPULARIDAD:
        artistas[fila[0]] = (fila[1], popularidad, int(fila[5]), fila[7])

with open(SALIDA / "artistas.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "nombre", "popularidad", "seguidores", "generos"])
    for id_, datos in artistas.items():
        w.writerow([id_, *datos])
print(f"  {len(artistas)} artistas guardados")


# ---------- 2) Canciones -> artistas (colaboraciones) ----------
# columnas: trackid, artistid
print("Leyendo canciones (esto tarda unos minutos)...")
tracks = defaultdict(list)
for l in filas_insert(DATOS / "spotify_track_artist.sql"):
    track, artista = l[1:-1].split("', '")
    if artista in artistas:              # filtramos para ahorrar memoria
        tracks[track].append(artista)

pesos = defaultdict(int)
for lista in tracks.values():
    if len(lista) > 1:
        for a, b in combinations(sorted(set(lista)), 2):
            pesos[(a, b)] += 1

with open(SALIDA / "colaboraciones.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["artista1", "artista2", "peso"])
    for (a, b), p in pesos.items():
        w.writerow([a, b, p])
print(f"  {len(pesos)} colaboraciones guardadas")
print("Listo.")