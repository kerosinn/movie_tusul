import re,json,pathlib,html
p=pathlib.Path('data/raw')
for name in ['kinosan_terms.html','kinosan_home.html']:
 s=(p/name).read_text(encoding='utf-8')
 if 'terms' in name:
  s=re.sub(r'<script\b[^>]*>.*?</script>','',s,flags=re.S)
  print(html.unescape(re.sub('<[^>]+>',' ',s)))
 else:
  for x in re.findall(r'self\.__next_f\.push\(\[1,("(?:\\.|[^"\\])*")\]\)',s):
   t=json.loads(x)
   if any(w in t.lower() for w in ['movie_name','moviename','movies','title','genre']): print(t[:24000])
