"""Publica Reels en Instagram y en la Página de Facebook por la API oficial de Meta,
y saca estadísticas (Instagram Insights + Reels de la Página).

Sustituye a Metricool para Instagram (sin cupo de 20/mes). Usa la "Instagram API with
Facebook Login" (graph.facebook.com): un solo token de Página sirve para las dos redes.

Variables de entorno:
  META_PAGE_TOKEN   token de Página que no caduca (sacado de un token de usuario largo).
                    Es secreto: va en las variables del entorno cloud, nunca en el chat ni el repo.
  META_PAGE_ID      opcional (se averigua con el token)
  META_IG_ID        opcional (se averigua: cuenta de Instagram vinculada a la Página)

Uso:
  python3 meta_publish.py comprobar
  python3 meta_publish.py ig-reel video.mp4 --texto-archivo texto.txt [--portada-url URL]
          [--portada-seg 1.5] [--sin-feed] [--prueba]
  python3 meta_publish.py fb-reel video.mp4 --texto-archivo texto.txt [--titulo T]
          [--programar 2026-12-08T06:00:00+01:00] [--portada-url URL]
  python3 meta_publish.py cola  [--archivo cola-meta.json] [--ahora ISO]   # publica lo que toque
  python3 meta_publish.py estadisticas [--dias 30] [--json salida.json]
  python3 meta_publish.py borrar-ig MEDIA_ID                               # necesita instagram_manage_contents

Instagram no permite programar por API: lo programado va a la cola (cola-meta.json) y una
tarea programada diaria ejecuta `cola` a la hora. Facebook sí programa solo (--programar).
Máximo 1 Reel de Instagram al día (regla del canal): `cola` y `ig-reel` lo comprueban.
"""
import argparse
import datetime as dt
import json
import os
import sys
import time

import requests

API = "v27.0"
GRAPH = f"https://graph.facebook.com/{API}"
RUPLOAD_IG = f"https://rupload.facebook.com/ig-api-upload/{API}"
RUPLOAD_FB = f"https://rupload.facebook.com/video-upload/{API}"
MADRID = dt.timezone(dt.timedelta(hours=1))  # invierno; para fechas de la cola se usa el offset del ISO
COLA_DEF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cola-meta.json")


class MetaError(RuntimeError):
    pass


def token():
    t = os.environ.get("META_PAGE_TOKEN", "").strip()
    if not t:
        sys.exit("Falta META_PAGE_TOKEN en el entorno (ver pipeline/META-API.md).")
    return t


def api(method, path, **params):
    url = path if path.startswith("http") else f"{GRAPH}/{path.lstrip('/')}"
    params.setdefault("access_token", token())
    r = requests.request(method, url, params=params if method == "GET" else None,
                         data=None if method == "GET" else params, timeout=120)
    try:
        j = r.json()
    except ValueError:
        raise MetaError(f"{method} {path}: HTTP {r.status_code} {r.text[:300]}")
    if r.status_code >= 400 or "error" in j:
        e = j.get("error", j)
        raise MetaError(f"{method} {path}: {e.get('message', e)} (code {e.get('code')}, sub {e.get('error_subcode')})")
    return j


_ids = {}


def ids():
    if _ids:
        return _ids
    page = os.environ.get("META_PAGE_ID") or api("GET", "me", fields="id")["id"]
    ig = os.environ.get("META_IG_ID")
    if not ig:
        j = api("GET", page, fields="instagram_business_account,name")
        ig = (j.get("instagram_business_account") or {}).get("id")
    _ids.update(page=page, ig=ig)
    return _ids


def leer_texto(args):
    if getattr(args, "texto_archivo", None):
        with open(args.texto_archivo, encoding="utf-8") as f:
            return f.read().strip()
    return (getattr(args, "texto", None) or "").strip()


# ---------------------------------------------------------------- comprobar
def comprobar(_args):
    t = token()
    info = api("GET", "debug_token", input_token=t)["data"]
    caduca = info.get("expires_at", 0)
    print("Token válido:", info.get("is_valid"), "| tipo:", info.get("type"),
          "| caduca:", "nunca" if not caduca else dt.datetime.fromtimestamp(caduca).isoformat())
    if info.get("data_access_expires_at"):
        print("Acceso a datos hasta:", dt.datetime.fromtimestamp(info["data_access_expires_at"]).isoformat())
    print("Permisos:", ", ".join(sorted(info.get("scopes", []))))
    i = ids()
    page = api("GET", i["page"], fields="name,link,followers_count,fan_count")
    print(f"Página: {page.get('name')} ({i['page']}) seguidores={page.get('followers_count')} {page.get('link')}")
    if not i["ig"]:
        print("AVISO: la Página no tiene cuenta de Instagram vinculada.")
        return
    ig = api("GET", i["ig"], fields="username,followers_count,media_count")
    print(f"Instagram: @{ig.get('username')} ({i['ig']}) seguidores={ig.get('followers_count')} publicaciones={ig.get('media_count')}")
    lim = api("GET", f"{i['ig']}/content_publishing_limit", fields="quota_usage,config")
    print("Cupo API Instagram (24 h):", json.dumps(lim.get("data", lim)))


# ---------------------------------------------------------------- Instagram
def reels_ig_hoy(ig_id, dia):
    """Cuántos Reels hay ya publicados en Instagram ese día (hora de Madrid)."""
    j = api("GET", f"{ig_id}/media", fields="id,timestamp,media_product_type", limit=10)
    n = 0
    for m in j.get("data", []):
        ts = dt.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(MADRID)
        if ts.date() == dia and m.get("media_product_type") == "REELS":
            n += 1
    return n


def ig_reel(video, texto, portada_url=None, portada_seg=None, feed=True, forzar=False, video_url=None):
    """Con video_url (URL pública) Instagram descarga el vídeo él mismo: es lo fiable.
    La subida local reanudable a rupload dio ProcessingFailedError con el token de Página (11-dic)."""
    i = ids()
    if not i["ig"]:
        raise MetaError("No hay cuenta de Instagram vinculada a la Página.")
    hoy = dt.datetime.now(MADRID).date()
    if not forzar and reels_ig_hoy(i["ig"], hoy) >= 1:
        raise MetaError("Ya hay un Reel publicado hoy en Instagram (máx. 1 al día). Usa --forzar si de verdad toca.")
    params = dict(media_type="REELS", upload_type="resumable", caption=texto,
                  share_to_feed="true" if feed else "false")
    if portada_url:
        params["cover_url"] = portada_url
    if portada_seg is not None:
        params["thumb_offset"] = str(int(portada_seg * 1000))
    if video_url:
        params.pop("upload_type")
        params["video_url"] = video_url
    cont = api("POST", f"{i['ig']}/media", **params)["id"]
    if not video_url:
        size = os.path.getsize(video)
        with open(video, "rb") as f:
            r = requests.post(f"{RUPLOAD_IG}/{cont}", data=f, timeout=600, headers={
                "Authorization": f"OAuth {token()}", "offset": "0", "file_size": str(size)})
        if r.status_code >= 400 or not r.json().get("success"):
            raise MetaError(f"Subida a Instagram falló: HTTP {r.status_code} {r.text[:300]}")
    for _ in range(60):  # hasta ~10 min de procesado
        st = api("GET", cont, fields="status_code,status")
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise MetaError(f"Instagram no pudo procesar el vídeo: {st}")
        time.sleep(10)
    else:
        raise MetaError(f"Instagram sigue procesando tras 10 min (contenedor {cont}).")
    media = api("POST", f"{i['ig']}/media_publish", creation_id=cont)["id"]
    link = api("GET", media, fields="permalink").get("permalink")
    return {"red": "instagram", "id": media, "url": link, "contenedor": cont}


# ---------------------------------------------------------------- Facebook
def fb_portada(vid, imagen):
    """Pone una portada propia (bytes JPEG 9:16, máx. 10 MB) a un Reel de la Página ya subido."""
    r = requests.post(f"{GRAPH}/{vid}/thumbnails", timeout=120,
                      data={"access_token": token(), "is_preferred": "true"},
                      files={"source": ("portada.jpg", imagen, "image/jpeg")})
    try:
        j = r.json()
    except ValueError:
        raise MetaError(f"Portada de Facebook: HTTP {r.status_code} {r.text[:200]}")
    if r.status_code >= 400 or not j.get("success"):
        raise MetaError(f"Portada de Facebook: {j.get('error', j)}")


def fb_poner_portada(vid, portada_url):
    """Espera a que Facebook procese el Reel y le pone la portada. Nunca hace fallar la publicación."""
    try:
        img = requests.get(portada_url, timeout=60)
        img.raise_for_status()
        for _ in range(12):  # hasta ~2 min
            st = api("GET", vid, fields="status").get("status", {})
            if st.get("processing_phase", {}).get("status") == "complete":
                break
            time.sleep(10)
        fb_portada(vid, img.content)
        return "ok"
    except (MetaError, requests.RequestException) as e:
        print("AVISO: Reel de Facebook publicado, pero sin portada:", vid, e)
        return f"sin portada: {e}"


def fb_reel(video, texto, titulo=None, programar=None, portada_url=None):
    i = ids()
    ini = api("POST", f"{i['page']}/video_reels", upload_phase="start")
    vid = ini["video_id"]
    size = os.path.getsize(video)
    with open(video, "rb") as f:
        r = requests.post(f"{RUPLOAD_FB}/{vid}", data=f, timeout=600, headers={
            "Authorization": f"OAuth {token()}", "offset": "0", "file_size": str(size)})
    if r.status_code >= 400 or not r.json().get("success"):
        raise MetaError(f"Subida a Facebook falló: HTTP {r.status_code} {r.text[:300]}")
    params = dict(video_id=vid, upload_phase="finish", description=texto)
    if titulo:
        params["title"] = titulo
    if programar:
        when = dt.datetime.fromisoformat(programar)
        params.update(video_state="SCHEDULED", scheduled_publish_time=str(int(when.timestamp())))
    else:
        params["video_state"] = "PUBLISHED"
    api("POST", f"{i['page']}/video_reels", **params)
    res = {"red": "facebook", "id": vid, "url": f"https://www.facebook.com/reel/{vid}",
           "programado": programar}
    if portada_url:
        res["portada"] = fb_poner_portada(vid, portada_url)
    return res


# ---------------------------------------------------------------- cola
def descargar(url):
    import tempfile
    fd, tmp = tempfile.mkstemp(suffix=".mp4")
    with requests.get(url, stream=True, timeout=300) as r, os.fdopen(fd, "wb") as f:
        r.raise_for_status()
        for chunk in r.iter_content(1 << 20):
            f.write(chunk)
    return tmp


def cola(args):
    """Publica las entradas de la cola cuya hora ya ha llegado y no están hechas.

    Formato de cola-meta.json: lista de objetos
      {"cuando": "2026-12-08T06:00:00+01:00", "red": "instagram"|"facebook",
       "video": "ruta/relativa.mp4" (relativa a la carpeta padre de la cola)
          o "video_url": "https://..." (se descarga a un temporal),
       "texto_archivo": "videos/es-alert/desc_ig_s1.txt" | "texto": "...",
       "portada_url": opcional, "titulo": opcional, "hecho": null}
    Facebook se puede programar en el momento con fb-reel --programar; aquí solo se usa
    cuando se quiere publicar en directo.
    """
    path = os.path.abspath(args.archivo)
    base = os.path.abspath(os.path.join(os.path.dirname(path), ".."))
    with open(path, encoding="utf-8") as f:
        items = json.load(f)
    ahora = dt.datetime.fromisoformat(args.ahora) if args.ahora else dt.datetime.now(dt.timezone.utc)
    hechos = 0
    portadas = []  # las de Facebook van al final, con la cola ya guardada
    for it in items:
        if it.get("hecho") or dt.datetime.fromisoformat(it["cuando"]) > ahora:
            continue
        texto = it.get("texto") or open(os.path.join(base, it["texto_archivo"]), encoding="utf-8").read().strip()
        nombre = it.get("video") or it.get("video_url")
        try:
            if it["red"] == "instagram" and it.get("video_url"):
                res = ig_reel(None, texto, it.get("portada_url"), it.get("portada_seg"),
                              video_url=it["video_url"])
            elif it["red"] == "instagram":
                res = ig_reel(os.path.join(base, it["video"]), texto, it.get("portada_url"), it.get("portada_seg"))
            else:
                video = descargar(it["video_url"]) if it.get("video_url") else os.path.join(base, it["video"])
                # sin portada propia, usa la del Reel de Instagram del mismo vídeo
                portada = it.get("portada_url") or next(
                    (o["portada_url"] for o in items if o["red"] == "instagram" and o.get("portada_url")
                     and nombre and (o.get("video") or o.get("video_url")) == nombre), None)
                res = fb_reel(video, texto, it.get("titulo"))
                if portada:
                    portadas.append((res["id"], portada))
            it["hecho"] = {"cuando": dt.datetime.now(dt.timezone.utc).isoformat(), **res}
            it.pop("error", None)
            hechos += 1
            print("OK", it["red"], nombre, res.get("url"))
        except (MetaError, requests.RequestException, OSError) as e:
            it["error"] = str(e)
            print("ERROR", it["red"], nombre, e)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
    print(f"{hechos} publicado(s).")
    for vid, url in portadas:
        print("Portada de Facebook", vid, fb_poner_portada(vid, url))


# ---------------------------------------------------------------- estadísticas
REEL_METRICS = ["views", "reach", "likes", "comments", "shares", "saved",
                "total_interactions", "ig_reels_avg_watch_time"]


def insights_media(mid, metrics):
    try:
        j = api("GET", f"{mid}/insights", metric=",".join(metrics))
    except MetaError:
        out = {}
        for m in metrics:  # una métrica no disponible tumba la consulta entera
            try:
                d = api("GET", f"{mid}/insights", metric=m)["data"]
                out[m] = d[0]["values"][0]["value"] if d else None
            except MetaError:
                out[m] = None
        return out
    return {d["name"]: d["values"][0]["value"] for d in j.get("data", [])}


def estadisticas(args):
    i = ids()
    desde = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=args.dias)
    res = {"fecha": dt.datetime.now(MADRID).isoformat(timespec="minutes"), "instagram": {}, "facebook": {}}
    if i["ig"]:
        cuenta = api("GET", i["ig"], fields="username,followers_count,media_count")
        res["instagram"]["cuenta"] = cuenta
        reels = []
        j = api("GET", f"{i['ig']}/media", fields="id,caption,timestamp,permalink,media_product_type", limit=50)
        for m in j.get("data", []):
            ts = dt.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
            if ts < desde or m.get("media_product_type") != "REELS":
                continue
            met = insights_media(m["id"], REEL_METRICS)
            reels.append({"id": m["id"], "fecha": m["timestamp"], "url": m.get("permalink"),
                          "texto": (m.get("caption") or "").split("\n")[0][:80], **met})
        res["instagram"]["reels"] = reels
        try:
            hasta = int(time.time())
            acc = api("GET", f"{i['ig']}/insights", metric="views,reach,follows_and_unfollows,profile_views",
                      period="day", metric_type="total_value", since=hasta - 86400 * min(args.dias, 30), until=hasta)
            res["instagram"]["periodo"] = {d["name"]: d.get("total_value", {}).get("value") for d in acc["data"]}
        except MetaError as e:
            res["instagram"]["periodo_error"] = str(e)
    page = api("GET", i["page"], fields="name,followers_count")
    res["facebook"]["pagina"] = page
    fb = []
    try:
        j = api("GET", f"{i['page']}/video_reels", fields="id,description,created_time,permalink_url", limit=50)
        for v in j.get("data", []):
            try:
                vi = api("GET", f"{v['id']}/video_insights")
                met = {d["name"]: d["values"][0]["value"] for d in vi.get("data", [])
                       if d["name"] in ("blue_reels_play_count", "fb_reels_total_plays", "post_impressions_unique",
                                        "post_video_avg_time_watched", "post_video_likes_by_reaction_type")}
            except MetaError:
                met = {}
            fb.append({"id": v["id"], "fecha": v.get("created_time"), "url": v.get("permalink_url"),
                       "texto": (v.get("description") or "")[:80], **met})
    except MetaError as e:
        res["facebook"]["error"] = str(e)
    res["facebook"]["reels"] = fb
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
    c = res["instagram"].get("cuenta", {})
    print(f"Instagram @{c.get('username')}: {c.get('followers_count')} seguidores")
    for r in res["instagram"].get("reels", []):
        print(f"  {r['fecha'][:10]} vistas={r.get('views')} alcance={r.get('reach')} likes={r.get('likes')} "
              f"guardados={r.get('saved')} compartidos={r.get('shares')}  {r['texto']}")
    if res["instagram"].get("periodo"):
        print("  Periodo:", res["instagram"]["periodo"])
    print(f"Facebook {page.get('name')}: {page.get('followers_count')} seguidores, {len(fb)} Reels")
    for r in fb:
        print(f"  {str(r['fecha'])[:10]} reproducciones={r.get('blue_reels_play_count') or r.get('fb_reels_total_plays')}  {r['texto']}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("comprobar")
    a = sub.add_parser("ig-reel")
    a.add_argument("video")
    a.add_argument("--texto")
    a.add_argument("--texto-archivo")
    a.add_argument("--portada-url")
    a.add_argument("--portada-seg", type=float)
    a.add_argument("--sin-feed", action="store_true")
    a.add_argument("--forzar", action="store_true", help="saltarse el máx. de 1 Reel al día")
    b = sub.add_parser("fb-reel")
    b.add_argument("video")
    b.add_argument("--texto")
    b.add_argument("--texto-archivo")
    b.add_argument("--titulo")
    b.add_argument("--programar", help="ISO con zona, 10 min a 29 días vista")
    b.add_argument("--portada-url")
    c = sub.add_parser("cola")
    c.add_argument("--archivo", default=COLA_DEF)
    c.add_argument("--ahora")
    d = sub.add_parser("estadisticas")
    d.add_argument("--dias", type=int, default=30)
    d.add_argument("--json")
    e = sub.add_parser("borrar-ig")
    e.add_argument("media_id")
    args = p.parse_args()
    try:
        if args.cmd == "comprobar":
            comprobar(args)
        elif args.cmd == "ig-reel":
            print(json.dumps(ig_reel(args.video, leer_texto(args), args.portada_url, args.portada_seg,
                                     not args.sin_feed, args.forzar), ensure_ascii=False))
        elif args.cmd == "fb-reel":
            print(json.dumps(fb_reel(args.video, leer_texto(args), args.titulo, args.programar,
                                     args.portada_url), ensure_ascii=False))
        elif args.cmd == "cola":
            cola(args)
        elif args.cmd == "estadisticas":
            estadisticas(args)
        elif args.cmd == "borrar-ig":
            print(api("DELETE", args.media_id))
    except MetaError as e:
        sys.exit(f"ERROR: {e}")


if __name__ == "__main__":
    main()
