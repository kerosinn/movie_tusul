"""Apply country/director enrichment by IMDb identity; preserve conflicts for review."""
import collections,json
from collect_dataset import OUT,save
from prepare_dataset import read
movies=read('master_movies.csv');sources=read('master_sources.csv');reviews=read('master_review_queue.csv')
byid=collections.defaultdict(list)
for x in read('wikidata_by_imdb.csv'):byid[x['imdb']].append(x)
applied=0;countries=0;directors=0
for m in movies:
 rr=byid.get(m['imdb_id'],[])
 if not rr:continue
 entities={x['film'] for x in rr}
 if len(entities)!=1:
  reviews.append({'movie_id':m['movie_id'],'reason':'multiple_wikidata_entities_share_imdb_id','candidate_ids':'|'.join(sorted(entities))});continue
 entity=next(iter(entities));qid=entity.rsplit('/',1)[-1];applied+=1
 cs={x['country'] for x in rr if x['country']}
 if cs:
  ismon=bool(cs&{'http://www.wikidata.org/entity/Q711','http://www.wikidata.org/entity/Q212056'})
  newgroup='mongolian' if ismon else 'foreign'
  if m['movie_id'].startswith('kinosan:') and newgroup=='foreign':
   m['catalog_group']='unknown'
   reviews.append({'movie_id':m['movie_id'],'reason':'kinosan_catalog_vs_wikidata_country_conflict','candidate_ids':qid})
  else:m['catalog_group']=newgroup
  m['production_countries']='|'.join(sorted({x['countryLabel'] for x in rr if x['countryLabel']}));countries+=1
  m['classification_status']='wikidata_country_via_imdb_candidate_identity'
  m['classification_basis']+='|wikidata:'+qid
 if not m['director']:
  m['director']='|'.join(sorted({x['directorLabel'] for x in rr if x['directorLabel'] and not x['directorLabel'].startswith('Q')}))
  if m['director']:m['director_source']='wikidata:'+qid;directors+=1
 m['wikidata_id']=qid;m['wikidata_match_status']='imdb_id_bridge_from_catalog_candidate'
 m['feature_text']=' '.join(str(m[f]).replace('|',' ') for f in ['genres','overview','director','cast'])
 if not any(s['movie_id']==m['movie_id'] and s['source_id']=='wikidata:'+qid for s in sources):
  sources.append({'movie_id':m['movie_id'],'source_id':'wikidata:'+qid,'title':m['title'],'year':m['year'],'source_url':'https://www.wikidata.org/wiki/'+qid})
save('master_movies.csv',movies)
for group in ['mongolian','foreign','unknown']:save('movies_'+group+'.csv',[m for m in movies if m['catalog_group']==group],list(movies[0]))
save('master_sources.csv',sources)
save('master_review_queue.csv',reviews,['movie_id','reason','candidate_ids'])
# Keep earlier UI filenames consistent with the final canonical catalogue.
save('catalog_with_groups.csv',movies)
save('foreign_catalog.csv',[m for m in movies if m['catalog_group']=='foreign'],list(movies[0]))
save('origin_review_queue.csv',[m for m in movies if m['catalog_group']=='unknown'],list(movies[0]))
q=json.loads((OUT/'master_quality.json').read_text(encoding='utf-8'))
q['catalog_groups']=dict(collections.Counter(m['catalog_group'] for m in movies))
q['missing_fields']={f:sum(not m[f] for m in movies) for f in q['missing_fields']}
q['wikidata_matched_movie_candidates']=sum(bool(m['wikidata_id']) for m in movies)
q['wikidata_imdb_bridge_records']=applied;q['wikidata_country_records']=countries;q['wikidata_directors_added']=directors
q['review_queue_rows']=len(reviews)
(OUT/'master_quality.json').write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'catalog_groups_summary.json').write_text(json.dumps({'groups':q['catalog_groups'],'classification':'Source catalogue groups plus Wikidata country statements; see per-record status.','imdb_matched_candidates':q['imdb_unique_exact_title_year_candidates']},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'country_enriched':countries,'directors_added':directors,'groups':q['catalog_groups'],'review_rows':len(reviews)},indent=2))
