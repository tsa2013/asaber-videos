# Publicar en Instagram y Facebook por la API de Meta

Objetivo (Tono, 4-dic-2026): dejar Metricool (20 publicaciones/mes) y publicar los Reels
por la API oficial, como YouTube. Script: `src/meta_publish.py`.

## Cómo está montado
- "Instagram API with Facebook Login" en `graph.facebook.com` (v27.0). Un único token de
  Página sirve para la Página de Facebook y para la cuenta de Instagram vinculada a ella.
- Subida local reanudable a `rupload.facebook.com` (no hace falta URL pública).
- App de Meta "A Saber Publicador" (id 29594065743618103) en modo **Live** desde el 5-dic-2026
  (en desarrollo lo publicado solo lo veían los roles de la app). Usa acceso estándar a los
  permisos, suficiente porque solo publica en cuentas de sus administradores.
- Token: `META_PAGE_TOKEN` en las variables del entorno cloud (como `YT_*`). Token de Página
  sacado de un token de usuario ampliado (60 días) → no caduca, salvo cambio de contraseña
  o bloqueo de seguridad de Meta. `python3 meta_publish.py comprobar` lo verifica.
- Guía de configuración para Tono: https://claude.ai/artifact/LbQtSDU2i7mggddBRFJWbM

## Límites
- Instagram: 100 publicaciones por API cada 24 h (regla del canal: 1 Reel al día; el script
  lo comprueba). Instagram NO programa por API → cola `meta-api/cola-meta.json` (repo, rama
  claude/project-thread-1dh90q) + tarea programada diaria 6:03 Madrid
  (trig_01GB2uyp3yV2JZfZ52CJftHV) que ejecuta `meta_publish.py cola` y sube la cola.
- Facebook Reels: 30 por API cada 24 h; 3-90 s, 9:16. Sí programa (`--programar`, de 10 min
  a 29 días vista).

## Comandos
```
python3 meta_publish.py comprobar
python3 meta_publish.py ig-reel video.mp4 --texto-archivo texto.txt [--portada-url URL]
python3 meta_publish.py fb-reel video.mp4 --texto-archivo texto.txt --programar 2026-12-08T06:00:00+01:00
python3 meta_publish.py cola
python3 meta_publish.py estadisticas --dias 30 --json stats.json
```

## Estadísticas
Instagram Insights por Reel: views, reach, likes, comments, shares, saved,
total_interactions, ig_reels_avg_watch_time (los datos pueden tardar hasta 48 h).
Cuenta: seguidores y, del periodo, views, reach, follows_and_unfollows, profile_views.
Facebook: seguidores de la Página y reproducciones de cada Reel.

## Cola (`cola-meta.json`)
Lista de entradas: `cuando` (ISO con zona), `red` (instagram|facebook), `video_url` (se descarga)
o `video` (ruta relativa), `texto`, `portada_url` (IG), `metricool_id` (si venía de Metricool).
El script marca cada entrada con `hecho` (ids publicados) o `error`.
