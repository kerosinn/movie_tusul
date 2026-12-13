import urllib.request,pathlib,re,json,html
from prepare_dataset import read
P=pathlib.Path('data/raw/new_sources')
def fetch(url,name):
 try:
  with urllib.request.urlopen(url,timeout=25) as r:s=r.read().decode('utf-8',errors='replace')
  (P/name).write_text(s,encoding='utf-8');return s
 except Exception as e:print(name,str(e),flush=True);return ''
r=read('mongolkino_feature_comparison.csv')
s=fetch(r[1]['source_url'],'archive_detail_sample.html')
ss=re.sub(r'<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>','',s,flags=re.S|re.I)
print('ARCHIVE DETAIL TEXT',html.unescape(re.sub('<[^>]+>',' ',ss))[:18000],flush=True)
for n,base,script in [('ori','https://www.ori.mn/','main.cf82e3d5706b182b.js'),('voo','https://voo.mn/','calcifer/main.ba0e039df433bbb7.js')]:
 robots=fetch(base+'robots.txt',n+'_robots.txt');print(n,'ROBOTS',robots[:2000],flush=True)
 js=fetch(base+script,n+'_main.js')
 print(n,'DOMAINS',sorted(set(re.findall(r'https?://[a-zA-Z0-9._:-]+',js))),flush=True)
 for term in ['apiUrl','apiURL','baseUrl','baseURL','/movies','/contents','/content/','/categories']:
  matches=list(re.finditer(re.escape(term),js))
  if matches:print(n,term,[js[max(0,m.start()-60):m.start()+140] for m in matches[:3]],flush=True)
