"""Conservative, attributed country/credit enrichment; never generates plots."""
import collections, datetime, json, re, urllib.parse
from collect_dataset import get, OUT, save
from prepare_dataset import read

movies=read('master_movies_audited.csv')
fields=['production_countries','year','genres_combined','director','cast','runtime_minutes','poster_url']
before={f:sum(not m.get(f,'').strip() for m in movies) for f in fields}
ids=sorted({m['imdb_id'] for m in movies if m['imdb_id'] and not m['production_countries']})
evidence=[]; errors=[]
for start in range(0,len(ids),50):
 vals=' '.join('"'+i+'"' for i in ids[start:start+50])
 query='''SELECT ?imdb ?film ?filmLabel ?date ?country ?countryLabel ?director ?directorLabel WHERE {
 VALUES ?imdb {'''+vals+'''} ?film wdt:P345 ?imdb.
 OPTIONAL {?film wdt:P577 ?date} OPTIONAL {?film wdt:P495 ?country}
 OPTIONAL {?film wdt:P57 ?director}
 SERVICE wikibase:label {bd:serviceParam wikibase:language "en,mn"} }'''
 url='https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(query)
 try:
  data=get(url)
  evidence.extend({**{k:v['value'] for k,v in x.items()},'query_url':url} for x in data['results']['bindings'])
 except Exception as exc: errors.append({'batch':start,'error':str(exc)})
 print('Country source lookup',min(start+50,len(ids)),len(ids),flush=True)
save('missing_metadata_wikidata_evidence.csv',evidence, ['imdb','film','filmLabel','date','country','countryLabel','director','directorLabel','query_url'])
byid=collections.defaultdict(list)
for x in evidence: byid[x['imdb']].append(x)
changes=[]; review=[]
def norm(s): return re.sub(r'[^\w]','',s.casefold())
for m in movies:
 rr=byid.get(m['imdb_id'],[])
 if not rr: continue
 entities={x['film'] for x in rr}
 years={x.get('date','')[:4] for x in rr if x.get('date')}
 # Date must independently agree (allow local release one calendar year later).
 year=m.get('original_release_year') or m['year']
 date_ok=year.isdigit() and any(y.isdigit() and abs(int(year)-int(y))<=1 for y in years)
 title_ok=any(norm(x.get('filmLabel',''))==norm(m['title']) for x in rr)
 if len(entities)!=1 or not date_ok or not title_ok:
  review.append({'movie_id':m['movie_id'],'title':m['title'],'imdb_id':m['imdb_id'],'reason':'Independent title/date identity check incomplete; no automatic fill','candidate_entities':'|'.join(sorted(entities))})
  continue
 source=next(iter(entities)).replace('http://www.wikidata.org/entity/','https://www.wikidata.org/wiki/')
 for field,label in [('production_countries','countryLabel'),('director','directorLabel')]:
  values=sorted({x[label] for x in rr if x.get(label) and not re.fullmatch(r'Q\d+',x[label])})
  if not m[field] and values:
   value='|'.join(values)
   changes.append({'movie_id':m['movie_id'],'title':m['title'],'field':field,'old_value':'','new_value':value,'source_url':source,'identity_check':'IMDb ID + matching source title + release year within 1','retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat()})
   m[field]=value
   m[field+'_source']=source
save('master_movies_audited.csv',movies,sorted(set().union(*(m.keys() for m in movies)),key=lambda k:list(movies[0]).index(k) if k in movies[0] else 1000))
save('metadata_fill_changes.csv',changes,['movie_id','title','field','old_value','new_value','source_url','identity_check','retrieved_at'])
save('metadata_identity_review.csv',review,['movie_id','title','imdb_id','reason','candidate_entities'])
for name,status in [('recommendation_catalog.csv','passes_basic_screen_not_semantically_verified'),('description_review_queue.csv','review'),('age21_classification_only.csv','metadata_only_no_plot_required_user_21plus')]:
 save(name,[m for m in movies if m['description_screening_status']==status],list(read('master_movies_audited.csv')[0]))
result={'missing_before':before,'missing_after':{f:sum(not m.get(f,'').strip() for m in movies) for f in fields},'changes':len(changes),'identity_review':len(review),'query_errors':errors,'policy':'No generated synopsis; no inference of country from language or platform; unresolved values remain empty.'}
(OUT/'audit/metadata_enrichment.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False))
