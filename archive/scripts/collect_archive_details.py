"""Collect advertised feature-film archive pages and extract only explicit plot sections."""
import urllib.request,pathlib,re,html,json,hashlib,time
from collect_dataset import OUT,save
from prepare_dataset import read
P=pathlib.Path('data/raw/new_sources/archive_pages');P.mkdir(exist_ok=True,parents=True)
rows=[];errors=[]
for i,r in enumerate(read('mongolkino_feature_comparison.csv'),1):
 u=r['source_url'];p=P/(hashlib.sha256(u.encode()).hexdigest()+'.html')
 try:
  if p.exists():s=p.read_text(encoding='utf-8')
  else:
   time.sleep(.2)
   with urllib.request.urlopen(u,timeout=25) as response:s=response.read().decode('utf-8',errors='replace')
   p.write_text(s,encoding='utf-8')
  body=re.search(r'<div class="entry-content">(.*?)</article>',s,re.S)
  raw=body[1] if body else ''
  lines=re.sub(r'<br\s*/?>|</p>|</div>','\n',raw,flags=re.I)
  lines=html.unescape(re.sub('<[^>]+>',' ',lines))
  lines='\n'.join(re.sub(r'\s+',' ',line).strip() for line in lines.splitlines() if line.strip())
  plot=re.search(r'Киноны\s*(?:агуулга|товч\s*агуулга)\s*[:：]?\s*\n(.*)',lines,re.S|re.I)
  overview=re.sub(r'\s+',' ',plot[1]).strip() if plot else ''
  rows.append(dict(r,overview=overview,detail_metadata_text=lines,plot_extraction='explicit_plot_heading' if plot else 'no_plot_heading_found'))
 except Exception as e:errors.append({'url':u,'error':str(e)})
 if i%20==0:
  save('mongolkino_feature_details.csv',rows)
  print('Archive feature pages',i,'/',201,'plots',sum(bool(x['overview']) for x in rows),flush=True)
save('mongolkino_feature_details.csv',rows)
(OUT/'audit/archive_collection_status.json').write_text(json.dumps({'records':len(rows),'plots':sum(bool(x['overview']) for x in rows),'errors':errors},ensure_ascii=False,indent=2),encoding='utf-8')
print('Archive complete',len(rows),'plots',sum(bool(x['overview']) for x in rows),flush=True)
