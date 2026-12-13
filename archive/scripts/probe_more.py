from inspect_sources import fetch
import re,json
for u,n in [('https://www.kinosan.mn/movie/list/37','kinosan_list.html'),('https://looktv.mn/RTEFacade/GetUnifiedList?client=json&statuses=published&filter_empty_categories=true&external_category_id=HOME_CATEGORY_FILTERS','looktv_filters.json'),('https://looktv.mn/RTEFacade/GetUnifiedList?client=json&external_category_id=LOOKTV_HOME_MOST_VIEWED','looktv_popular.json')]:
 s=fetch(u,n)
 if n.endswith('json'): print(s[:2500])
 else:
  print('scripts',re.findall(r'<script src="([^"]+)"',s))
  for x in re.findall(r'self\.__next_f\.push\(\[1,("(?:\\.|[^"\\])*")\]\)',s):
   t=json.loads(x)
   if 'movieName' in t: print(t[:1000])
