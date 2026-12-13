from inspect_sources import fetch,RAW
import re,json
s=fetch('https://www.kinosan.mn/allMovie','kinosan_all.html')
for p in re.findall(r'<script src="([^"]+)"',s):
 if '/app/allMovie/' in p:
  js=fetch('https://www.kinosan.mn'+p,'kinosan_all.js')
  for m in re.finditer('/api/',js): print(js[max(0,m.start()-100):m.start()+500])
s=(RAW/'looktv_app.js').read_text()
for m in re.finditer('Монгол',s):
 t=s[max(0,m.start()-350):m.start()+200]
 if any(w in t for w in ['uri:','external_category','VOD','value:']): print(t)
