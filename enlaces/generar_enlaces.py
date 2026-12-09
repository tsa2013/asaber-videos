"""Genera la página de enlaces "Vídeos completos" de A Saber (tipo Linktree, propia).

Lee temas.json (cada tema: largo + sus Shorts), pide a la API de YouTube título,
duración y hora de publicación de cada vídeo, y escribe index.html con los datos
dentro. La página solo enseña cada vídeo cuando ya es público (comprueba la hora
de publicación en el navegador), así que los vídeos programados aparecen solos.

Uso: python3 generar_enlaces.py [carpeta_salida]
Al programar un vídeo nuevo: añadir su tema a temas.json, ejecutar y subir
la carpeta a la rama gh-pages (ruta /videos/).
"""
import html, json, os, re, sys, urllib.parse, urllib.request
sys.path.insert(0, "/mnt/project-files/pipeline/src")
from youtube_upload import access_token

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "web")


def info(ids):
    tok = access_token()
    out = {}
    for i in range(0, len(ids), 50):
        u = "https://www.googleapis.com/youtube/v3/videos?" + urllib.parse.urlencode(
            dict(part="snippet,status,contentDetails", id=",".join(ids[i:i + 50])))
        r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": "Bearer " + tok})))
        for v in r["items"]:
            st = v["status"]
            if st["privacyStatus"] == "public":
                cuando = v["snippet"]["publishedAt"]
            elif st.get("publishAt"):
                cuando = st["publishAt"]
            else:
                continue  # privado sin fecha: no se enseña
            out[v["id"]] = dict(t=limpia(v["snippet"]["title"]), d=dur(v["contentDetails"]["duration"]), p=cuando)
    return out


def limpia(t):
    t = re.sub(r"\s*#\w+", "", t)
    t = re.sub(r"[\U0001F000-\U0001FFFF☀-➿️]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def dur(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso)
    h, mi, s = (int(x or 0) for x in m.groups())
    return f"{h * 60 + mi}:{s:02d}"


def main():
    temas = json.load(open(os.path.join(AQUI, "temas.json"), encoding="utf-8"))
    ids = [t["largo"] for t in temas] + [s for t in temas for s in t["shorts"]]
    meta = info(ids)
    datos = []
    for t in temas:
        if t["largo"] not in meta:
            print("Sin publicar ni programar, se omite:", t["tema"])
            continue
        datos.append(dict(tema=t["tema"], id=t["largo"], **meta[t["largo"]],
                          shorts=[dict(id=s, **meta[s]) for s in t["shorts"] if s in meta]))
    datos.sort(key=lambda x: x["p"], reverse=True)
    plantilla = open(os.path.join(AQUI, "plantilla.html"), encoding="utf-8").read()
    os.makedirs(SALIDA, exist_ok=True)
    js = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    open(os.path.join(SALIDA, "index.html"), "w", encoding="utf-8").write(plantilla.replace("/*DATOS*/[]", js))
    print(f"OK: {len(datos)} temas -> {SALIDA}/index.html")


if __name__ == "__main__":
    main()
