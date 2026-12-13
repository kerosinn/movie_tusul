from inspect_sources import fetch,RAW
import json
for u,n in [('https://cms.kinosan.mn/api/movie/all/list?userId=null&page=1&genre=&providerChannel=&contentRating=&erembe=new','kinosan_page_1.json'),('https://cms.kinosan.mn/api/movie/genre/list','kinosan_genres.json'),('https://cms.kinosan.mn/api/movie/provider-channel/list','kinosan_providers.json')]:
 s=fetch(u,n)
 try:
  d=json.loads(s); print(json.dumps(d,ensure_ascii=False)[:6000])
 except ValueError: pass
d=json.loads((RAW/'looktv_filters.json').read_text())
print('LOOKTV FILTERS',[(x['name'],x['externalId']) for x in d['response']])
