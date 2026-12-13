"""Test the language_code option advertised by the public LookTV client."""
import json,urllib.parse
from collect_dataset import get,OUT
from prepare_dataset import read
lookup={r['looktv_id']:r for r in read('looktv_movie_details.csv')}
ids=['174576','174572','434697','173630']
out=[]
for mid in ids:
 d=lookup[mid];url=d['source_url']+'&language_code=mon'
 try:
  r=get(url).get('response',{})
  if r.get('status')=='FAILURE':raise ValueError(str(r))
  out.append({'looktv_id':mid,'name':r.get('name'),'default_overview':d['overview'],'localized_overview':r.get('description'),'source_url':url})
 except Exception as e:out.append({'looktv_id':mid,'error':str(e)})
(OUT/'audit/localized_metadata_probe.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(out,ensure_ascii=False,indent=2))
