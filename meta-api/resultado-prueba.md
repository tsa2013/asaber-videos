# Resultado de la prueba de la API de Meta

Fecha: 5-dic-2026, hacia las 16:05 (hora de Madrid). Rama `claude/project-thread-1dh90q`.

**Resumen: todo funciona.** Token de Página válido y sin caducidad, Reel de prueba publicado en la Página de Facebook (no en Instagram) y estadísticas de Instagram y Facebook leídas sin errores. No se ha tocado `meta_publish.py`.

## Paso 3 · `python3 meta_publish.py comprobar`

```
Token válido: True | tipo: PAGE | caduca: nunca
Acceso a datos hasta: 2027-03-05T14:50:02
Permisos: business_management, instagram_basic, instagram_content_publish, instagram_manage_contents, instagram_manage_insights, pages_manage_posts, pages_read_engagement, pages_show_list, public_profile, read_insights
Página: A Saber (1562086523647391) seguidores=0 https://www.facebook.com/1562086523647391
Instagram: @asaberexplicadofacil (17841443984811634) seguidores=13 publicaciones=10
Cupo API Instagram (24 h): [{"quota_usage": 1, "config": {"quota_total": 100, "quota_duration": 86400}}]
exit=0
```

## Paso 4 · `python3 meta_publish.py fb-reel prueba_marte_s1.mp4 --texto-archivo prueba_marte_s1.txt`

Solo Facebook. Salida:

```
{"red": "facebook", "id": "1128692529961474", "url": "https://www.facebook.com/reel/1128692529961474", "programado": null}
exit=0
```

Estado a los 60 s (`GET /1128692529961474?fields=status,permalink_url,published,created_time`):

```
HTTP 200
{
  "status": {
    "video_status": "ready",
    "uploading_phase": {
      "status": "complete",
      "bytes_transferred": 5099893
    },
    "processing_phase": {
      "status": "complete"
    },
    "publishing_phase": {
      "status": "complete",
      "publish_status": "published",
      "publish_time": "2026-12-05T15:03:08+0000"
    },
    "copyright_check_status": {
      "status": "complete",
      "matches_found": false
    }
  },
  "permalink_url": "/reel/1128692529961474/",
  "published": true,
  "created_time": "2026-12-05T15:03:08+0000",
  "id": "1128692529961474"
}
```

Reel: https://www.facebook.com/reel/1128692529961474 (publicado 5-dic-2026 16:03 hora de Madrid, sin coincidencias de copyright).

## Paso 5 · `python3 meta_publish.py estadisticas --dias 30`

```
Instagram @asaberexplicadofacil: 13 seguidores
  2026-12-05 vistas=1002 alcance=851 likes=17 guardados=0 compartidos=0  Ir a Mercurio cuesta más que ir a Plutón: el Sol acelera la nave y lo difícil es
  2026-11-30 vistas=12 alcance=9 likes=3 guardados=0 compartidos=0  SpaceX atrapó al vuelo un cohete de 124 metros: la torre lo cogió con dos brazos
  2026-11-30 vistas=1425 alcance=1136 likes=30 guardados=1 compartidos=0  Nadie pisa la Luna desde 1972. No fue por falta de tecnología: fue por dinero. E
  2026-11-30 vistas=1632 alcance=1376 likes=27 guardados=0 compartidos=0  Musk iba a lanzar naves a Marte en 2026, pero en febrero cambió de plan: primero
  2026-11-25 vistas=1325 alcance=1179 likes=15 guardados=1 compartidos=2  Tesla FSD v15 enseña la calle desde arriba, como si un dron siguiera al coche. P
  2026-11-23 vistas=166 alcance=137 likes=5 guardados=0 compartidos=0  La electricidad de tu casa late 50 veces por segundo, igual en toda Europa. Si e
  2026-11-23 vistas=123 alcance=109 likes=4 guardados=0 compartidos=0  Ni ciberataque ni falta de energía. Los informes oficiales apuntan a otro culpab
  2026-11-23 vistas=309 alcance=273 likes=4 guardados=0 compartidos=0  Después del apagón, la red eléctrica de España hubo que encenderla desde cero, p
  2026-11-23 vistas=1337 alcance=1198 likes=15 guardados=1 compartidos=0  El 28 de abril de 2025, España y Portugal se quedaron sin luz en cuestión de seg
  2026-11-23 vistas=1457 alcance=1120 likes=24 guardados=3 compartidos=2  El apagón del 28 de abril de 2025 explicado segundo a segundo: así se vino abajo
  Periodo: {'views': 8667, 'reach': 7246, 'profile_views': 36}
Facebook A Saber: 0 seguidores, 1 Reels
  2026-12-05 reproducciones=0  Musk iba a lanzar naves a Marte en 2026, pero en febrero cambió de plan: primero
exit=0
```

## Notas

- `follows_and_unfollows` no aparece en el periodo de Instagram (Meta no da esa métrica a cuentas con menos de 100 seguidores); el resto sí.
- "Acceso a datos hasta 2027-03-05": Meta corta el acceso a datos a los 90 días si nadie usa la app; usarla (publicar o pedir estadísticas) lo renueva.
- La app sigue en modo desarrollo. Conviene abrir el Reel con una cuenta que no sea la de Tono (o sin sesión) para confirmar que lo ve todo el mundo antes de pasar la publicación de Instagram a la API.
- No hubo errores ni cambios en el código.
