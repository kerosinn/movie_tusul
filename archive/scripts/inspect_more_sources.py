import urllib.request,pathlib,re,html,json
P=pathlib.Path('data/raw/new_sources');P.mkdir(parents=True,exist_ok=True)
for name,u in [('mongolkino_robots','https://mongol-kino.mn/robots.txt'),('mongolkino_art','https://mongol-kino.mn/art'),('ori_home','https://www.ori.mn/'),('voo_home','https://voo.mn/')]:
 try:
  req=urllib.request.Request(u,headers={'User-Agent':'MongolianMovieResearch/0.1 (catalogue metadata quality review)'})
  with urllib.request.urlopen(req,timeout=25) as r:s=r.read().decode('utf-8',errors='replace')
  (P/(name+'.html')).write_text(s,encoding='utf-8')
  print(name,'bytes',len(s),flush=True)
  print('LINKS',json.dumps(sorted(set(re.findall(r'href=["\x27]([^"\x27]+)',s))),ensure_ascii=False)[:7000],flush=True)
  print('SCRIPTS',re.findall(r'<script[^>]+src=["\x27]([^"\x27]+)',s),flush=True)
  if name=='mongolkino_art':print(html.unescape(re.sub('<[^>]+>',' ',s))[-15000:],flush=True)
 except Exception as e:print(name,type(e).__name__,str(e),flush=True)
s=pathlib.Path('data/raw/looktv_app.js').read_text(encoding='utf-8')
for term in ['GetVideoInfo','GetVideo','VIDEO_INFO','VIDEO_DETAILS']:
 print('LOOK',term)
 for m in list(re.finditer(term,s))[:10]:print(s[max(0,m.start()-100):m.start()+350])
