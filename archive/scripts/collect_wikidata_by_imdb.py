"""Enrich matched IMDb identities using public Wikidata country/director statements."""
import json,urllib.parse
from collect_dataset import get,OUT,save
from prepare_dataset import read
ids=sorted({x['imdb_id'] for x in read('master_movies.csv') if x['imdb_id']})
rows=[];errors=[]
fields=['imdb','film','country','countryLabel','director','directorLabel']
for start in range(0,len(ids),100):
 vals=' '.join('"'+x+'"' for x in ids[start:start+100])
 query='''SELECT ?imdb ?film ?country ?countryLabel ?director ?directorLabel WHERE {
 VALUES ?imdb {'''+vals+'''}
 ?film wdt:P345 ?imdb.
 OPTIONAL {?film wdt:P495 ?country}
 OPTIONAL {?film wdt:P57 ?director}
 SERVICE wikibase:label {bd:serviceParam wikibase:language "mn,en"}
 }'''
 u='https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(query)
 try:
  d=get(u)
  rows.extend({k:x.get(k,{}).get('value','') for k in fields} for x in d['results']['bindings'])
 except Exception as e:errors.append({'batch_start':start,'error':str(e)})
 save('wikidata_by_imdb.csv',rows,fields)
 print('Wikidata IMDb bridge',min(start+100,len(ids)),'/',len(ids),'rows',len(rows),flush=True)
(OUT/'wikidata_by_imdb_status.json').write_text(json.dumps({'requested_ids':len(ids),'returned_ids':len({x['imdb'] for x in rows}),'rows':len(rows),'errors':errors},ensure_ascii=False,indent=2),encoding='utf-8')
