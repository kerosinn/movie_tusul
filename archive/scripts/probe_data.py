from inspect_sources import fetch
import json,re
for u,n in [('https://cms.kinosan.mn/api/menu/movie','kinosan_menu.json'),('https://cms.kinosan.mn/api/movie/detail/2981?userId=null','kinosan_movie_2981.json'),('https://cms.kinosan.mn/api/movie/where-to-watch/2981','kinosan_platform_2981.json'),('https://looktv.mn/robots.txt','looktv_robots_alt.txt'),('https://looktv.mn/app.min.js?v=1.0.32','looktv_app.js')]:
 s=fetch(u,n)
 if n.endswith('.json'): print(s[:13000])
 if n.endswith('.js'):
  for pat in [r'https?://[^\s"\x27<>]+',r'.{0,120}(?:/api/|catalog|anonymous|baseUrl|baseURL|vod/list).{0,180}']:
   print('APP',json.dumps(re.findall(pat,s)[:60],ensure_ascii=False))
