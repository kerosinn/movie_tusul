"""Recheck every empty catalogue synopsis using the client-advertised mon locale."""
import json,time
from collect_dataset import get,OUT,save
from prepare_dataset import read
R=read('master_movies.csv');D={r['looktv_id']:r for r in read('looktv_movie_details.csv')}
rows=[]
for m in R:
 if m['overview'].strip():continue
 for sid in m['source_ids'].split('|'):
  if not sid.startswith('looktv:'):continue
  mid=sid.split(':',1)[1];d=D[mid];u=d['source_url']+'&language_code=mon'
  try:
   x=get(u).get('response',{})
   if x.get('status')=='FAILURE':raise ValueError(str(x))
   rows.append({'movie_id':m['movie_id'],'looktv_id':mid,'title':m['title'],'overview_mon':x.get('description',''),
    'source_url':u,'status':'metadata_returned','error':''})
  except Exception as e:rows.append({'movie_id':m['movie_id'],'looktv_id':mid,'title':m['title'],'overview_mon':'','source_url':u,'status':'error','error':str(e)})
 if len(rows)%20==0:print('Localized empty-description checks',len(rows),flush=True)
save('looktv_missing_description_recheck.csv',rows)
q={'checked':len(rows),'usable_80plus':sum(len(r['overview_mon'].strip())>=80 for r in rows),'returned_dot_only':sum(r['overview_mon'].strip()=='.' for r in rows),'errors':sum(bool(r['error']) for r in rows)}
(OUT/'audit/missing_description_recheck.json').write_text(json.dumps(q,indent=2),encoding='utf-8')
print(json.dumps(q),flush=True)
