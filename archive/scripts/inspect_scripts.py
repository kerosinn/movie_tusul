from inspect_sources import fetch,RAW
import re,json
for fn in ['kinosan_detail.html','looktv_home_alt.html']:
 s=(RAW/fn).read_text(encoding='utf-8')
 print(fn,s if 'looktv' in fn else '')
 if 'kinosan' in fn:
  paths=re.findall(r'<script src="([^"]+)"',s)
  for p in paths:
   if '/app/' in p:
    js=fetch('https://www.kinosan.mn'+p,p.rsplit('/',1)[-1])
    for m in re.finditer(r'fetch\(|axios|/api/|cms\.kinosan|movieDetail|movie/detail|all-movie',js): print(js[max(0,m.start()-200):m.start()+450])
