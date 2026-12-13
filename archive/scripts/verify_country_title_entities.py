"""Keep title-based additions only when Wikidata identifies a film entity."""
import json,urllib.parse
from collect_dataset import get,save,OUT
from prepare_dataset import read
changes=read('country_title_search_changes.csv')
ids=sorted({x['source_url'].rsplit('/',1)[-1] for x in changes})
allowed=set();errors=[]
for start in range(0,len(ids),60):
 q='SELECT DISTINCT ?film WHERE { VALUES ?film {'+' '.join('wd:'+i for i in ids[start:start+60])+'} ?film wdt:P31/wdt:P279* wd:Q11424. }'
 url='https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(q)
 try:
  d=get(url);allowed.update(x['film']['value'].rsplit('/',1)[-1] for x in d['results']['bindings'])
 except Exception as exc:errors.append({'batch':start,'error':str(exc)})
 print('Film entity verification',min(start+60,len(ids)),len(ids),flush=True)
reject={x['movie_id'] for x in changes if x['source_url'].rsplit('/',1)[-1] not in allowed}
movies=read('master_movies_audited.csv');raw={m['movie_id']:m for m in read('master_movies.csv')}
for m in movies:
 if m['movie_id'] in reject:
  m['production_countries']='';m['production_countries_source']=''
  m['catalog_group']=raw[m['movie_id']]['catalog_group'];m['classification_status']=raw[m['movie_id']]['classification_status']
fields=list(movies[0]);save('master_movies_audited.csv',movies,fields)
save('country_title_search_changes.csv',[c for c in changes if c['movie_id'] not in reject],list(changes[0]))
save('country_title_entity_unresolved.csv',[c for c in changes if c['movie_id'] in reject],list(changes[0]))
save('metadata_fill_changes.csv',[c for c in read('metadata_fill_changes.csv') if not(c['movie_id'] in reject and c['identity_check'].startswith('Exact source title'))])
save('missing_country_movies.csv',[m for m in movies if not m['production_countries']],fields)
for name,status in [('recommendation_catalog.csv','passes_basic_screen_not_semantically_verified'),('description_review_queue.csv','review'),('age21_classification_only.csv','metadata_only_no_plot_required_user_21plus')]:save(name,[m for m in movies if m['description_screening_status']==status],fields)
result={'allowed_film_entities':len(allowed),'rejected_unverified_rows':len(reject),'kept_country_fills':len(changes)-len(reject),'remaining_missing':sum(not m['production_countries'] for m in movies),'errors':errors}
(OUT/'audit/country_entity_verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result))
