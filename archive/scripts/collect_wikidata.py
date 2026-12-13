"""Public Wikidata film metadata; CC0 structured statements, retain source URLs."""
import json,urllib.parse
from collect_dataset import get,OUT,save
query='''SELECT ?film ?filmLabel ?filmAltLabel ?title ?imdb ?date ?genre ?genreLabel ?director ?directorLabel ?country ?countryLabel WHERE {
 VALUES ?country {wd:Q711 wd:Q212056}
 ?film wdt:P495 ?country.
 ?film wdt:P31/wdt:P279* wd:Q11424.
 OPTIONAL {?film wdt:P345 ?imdb}
 OPTIONAL {?film wdt:P1476 ?title}
 OPTIONAL {?film wdt:P577 ?date}
 OPTIONAL {?film wdt:P136 ?genre}
 OPTIONAL {?film wdt:P57 ?director}
 SERVICE wikibase:label {bd:serviceParam wikibase:language "mn,en"}
}'''
url='https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(query)
try:
 d=get(url);rows=[]
 for x in d['results']['bindings']:rows.append({k:x.get(k,{}).get('value','') for k in d['head']['vars']})
 save('wikidata_mongolian_films.csv',rows,d['head']['vars'])
 (OUT/'wikidata_status.json').write_text(json.dumps({'rows':len(rows),'unique_entities':len({r['film'] for r in rows}),'query':query,'source_url':url,'license':'CC0'},ensure_ascii=False,indent=2),encoding='utf-8')
 print('Wikidata',len(rows),'rows',len({r['film'] for r in rows}),'films',flush=True)
except Exception as e:
 (OUT/'wikidata_status.json').write_text(json.dumps({'error':str(e),'query':query,'source_url':url},ensure_ascii=False,indent=2),encoding='utf-8')
 print(type(e).__name__,str(e),flush=True)
