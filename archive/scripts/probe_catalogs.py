from inspect_sources import fetch
import re,json
for u,n in [('https://www.kinosan.mn/movie/2981','kinosan_detail.html'),('https://www.kinosan.mn/movie','kinosan_catalog.html'),('https://univision.mn/movie-san','univision_catalog.html'),('https://looktv.mn/','looktv_home_alt.html')]:
 s=fetch(u,n)
 print('LINKS',n,json.dumps(sorted(set(re.findall(r'href="([^"]+)"',s))),ensure_ascii=False)[:8000])
