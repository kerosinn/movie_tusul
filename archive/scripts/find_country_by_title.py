"""Search public country statements by title/year, independent of IMDb coverage."""
import collections,json,re,urllib.parse,datetime
from collect_dataset import get,save,OUT
from prepare_dataset import read
movies=read('master_movies_audited.csv')
previous=read('country_title_search_changes.csv') if (OUT/'country_title_search_changes.csv').exists() else []
previous_ids={c['movie_id'] for c in previous}
targets=[m for m in movies if (not m['production_countries'] or m['movie_id'] in previous_ids) and m['year'].isdigit() and m['year']!='1900']
titles={}
for m in targets:
 t=re.sub(r'\s*\((?:19|20)\d{2}\)\s*$','',m['title']).strip()
 lang='mn' if re.search('[А-Яа-яӨөҮү]',t) else 'en'
 titles.setdefault((t,lang),[]).append(m)
items=sorted(titles); evidence=[];errors=[]
for start in range(0,len(items),35):
 vals=' '.join(json.dumps(t,ensure_ascii=False)+'@'+lang for t,lang in items[start:start+35])
 q='''SELECT ?title ?film ?date ?country ?countryLabel WHERE {
 VALUES ?title {'''+vals+'''}
 { ?film rdfs:label ?title } UNION { ?film wdt:P1476 ?title }
 ?film wdt:P495 ?country; wdt:P577 ?date.
 SERVICE wikibase:label {bd:serviceParam wikibase:language "en,mn"}
 }'''
 url='https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(q)
 try:
  data=get(url)
  for b in data['results']['bindings']:
   evidence.append({**{k:v['value'] for k,v in b.items()},'language':b['title'].get('xml:lang',''),'query_url':url})
 except Exception as exc:
  if getattr(exc,'code',None)==431:
   for part in range(start,min(start+35,len(items)),5):
    small=' '.join(json.dumps(t,ensure_ascii=False)+'@'+lang for t,lang in items[part:min(part+5,start+35)])
    smallurl='https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(q.replace(vals,small))
    try:
     data=get(smallurl)
     for b in data['results']['bindings']:evidence.append({**{k:v['value'] for k,v in b.items()},'language':b['title'].get('xml:lang',''),'query_url':smallurl})
    except Exception as subexc:errors.append({'batch':part,'error':str(subexc)})
  else:errors.append({'batch':start,'error':str(exc)})
 if start%175==0 or start+35>=len(items): print('Title country search',min(start+35,len(items)),'/',len(items),'statements',len(evidence),flush=True)
 save('country_title_search_evidence.csv',evidence,['title','film','date','country','countryLabel','language','query_url'])
bytitle=collections.defaultdict(list)
for x in evidence:bytitle[(x['title'],x['language'])].append(x)
changes=read('metadata_fill_changes.csv');new=[];sources=read('master_sources.csv')
for key,mm in titles.items():
 for m in mm:
  hits=[x for x in bytitle[key] if x['date'][:4]==m['year']]
  entities={x['film'] for x in hits}
  if len(entities)!=1:continue
  countries=sorted({x['countryLabel'] for x in hits if not re.fullmatch('Q[0-9]+',x['countryLabel'])})
  if not countries:continue
  url=next(iter(entities)).replace('http://www.wikidata.org/entity/','https://www.wikidata.org/wiki/')
  m['production_countries']='|'.join(countries);m['production_countries_source']=url
  m['catalog_group']='mongolian' if any(x['country'].endswith(('/Q711','/Q212056')) for x in hits) else 'foreign'
  m['classification_status']='wikidata_country_exact_title_year_unique_entity'
  c={'movie_id':m['movie_id'],'title':m['title'],'field':'production_countries','old_value':'','new_value':m['production_countries'],'source_url':url,'identity_check':'Exact source title, exact release year, single entity; no country inference from language/platform','retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat()}
  changes=[old for old in changes if not(old['movie_id']==m['movie_id'] and old['identity_check'].startswith('Exact source title'))]
  changes.append(c);new.append(c)
  if not any(s['movie_id']==m['movie_id'] and s['source_url']==url for s in sources):sources.append({'movie_id':m['movie_id'],'source_id':'country_title:'+url.rsplit('/',1)[-1],'title':m['title'],'year':m['year'],'source_url':url})
# Keep country conflict detail in a separate evidence file, not extra catalogue notes.
notes=[{'movie_id':m['movie_id'],'note':m['production_country_review_note']} for m in movies if m.get('production_country_review_note')]
if notes:save('country_source_conflicts.csv',notes)
for m in movies:m.pop('production_country_review_note',None)
fields=list(dict.fromkeys(k for m in movies for k in m))
for m in movies:
 for f in fields:m.setdefault(f,'')
save('master_movies_audited.csv',movies,fields);save('master_sources.csv',sources);save('metadata_fill_changes.csv',changes)
save('country_title_search_changes.csv',new,list(changes[0]))
save('missing_country_movies.csv',[m for m in movies if not m['production_countries']],fields)
for name,status in [('recommendation_catalog.csv','passes_basic_screen_not_semantically_verified'),('description_review_queue.csv','review'),('age21_classification_only.csv','metadata_only_no_plot_required_user_21plus')]:save(name,[m for m in movies if m['description_screening_status']==status],fields)
result={'target_movies':len(targets),'unique_titles_requested':len(items),'countries_filled':len(new),'missing_country_remaining':sum(not m['production_countries'] for m in movies),'errors':errors}
(OUT/'audit/country_title_search.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=False),flush=True)
