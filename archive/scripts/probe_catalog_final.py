from inspect_sources import fetch,RAW
import json,re
s=fetch('https://cms.kinosan.mn/api/menu/kino-dynamic','kinosan_menu_actual.json'); print(s[:4000])
s=(RAW/'kinosan_list.html').read_text()
for p in re.findall(r'<script src="([^"]+)"',s):
 if '/app/movie/list/' in p:
  js=fetch('https://www.kinosan.mn'+p,'kinosan_list.js')
  for m in re.finditer('/api/',js): print(js[max(0,m.start()-100):m.start()+450])
s=fetch('https://looktv.mn/RTEFacade/GetUnifiedList?client=json&external_category_id=LOOKTV_HOME_NOMADIA','looktv_mongolian_probe.json'); print(s[:1500])
