"""Apply row-specific public detail enrichment without hiding original source text."""
import collections,csv,json,re,html
from collect_dataset import OUT,save
from prepare_dataset import read
from match_imdb import titlekey
R=read('master_movies_audited.csv');D={r['looktv_id']:r for r in read('looktv_movie_details.csv')}
casts=0;directors=0;keywords=0;source_conflicts=0;good=[];review=[]
def normalized(s):return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',s or ''))).strip()
def script(s):
 cy=sum('\u0400'<=c<='\u04ff' for c in s);la=sum(c.isascii() and c.isalpha() for c in s)
 return 'cyrillic' if cy>la else 'latin'
for r in R:
 ids=[s.split(':',1)[1] for s in r['source_ids'].split('|') if s.startswith('looktv:')]
 ds=[D[x] for x in ids if x in D and not D[x]['error']]
 r['looktv_detail_evidence']='|'.join(d['source_url'] for d in ds)
 r['looktv_keywords']='';r['looktv_detail_check']='no_looktv_source' if not ids else 'detail_not_available'
 r['looktv_detail_overview']='';r['director_detail_comparison']='not_compared'
 if ds:
  r['looktv_detail_check']='metadata_read_by_advertised_asset_id'
  owner=r['overview_source'].split(':',1)[1] if r['overview_source'].startswith('looktv:') else ''
  d=next((d for d in ds if d['looktv_id']==owner),max(ds,key=lambda x:len(x['keywords'])+len(x['cast'])))
  r['looktv_keywords']='|'.join(sorted({d['keywords'] for d in ds if d['keywords']}))
  if r['looktv_keywords']:keywords+=1
  r['looktv_detail_overview']=d['overview']
  conflicts=[]
  if d['year'] and r['year'] and str(d['year'])!=str(r['year']):conflicts.append('detail_year_differs_from_catalog')
  if owner and normalized(d['overview'])!=normalized(r['overview_raw']):
   if script(d['overview'])!=script(r['overview_raw']):r['looktv_detail_check']='metadata_read_plot_language_variant_same_asset'
   else:conflicts.append('same_asset_plot_text_difference_needs_review')
  if not conflicts:
   if not r['cast'] and d['cast']:r['cast']=d['cast'];r['cast_source']='looktv_detail:'+d['looktv_id'];casts+=1
   if not r['director'] and d['director']:r['director']=d['director'];r['director_source']='looktv_detail:'+d['looktv_id'];directors+=1
  else:
   source_conflicts+=1;r['description_screening_status']='review'
   r['description_review_reasons']='|'.join(filter(None,[r['description_review_reasons']]+conflicts))
  if r['director'] and d['director']:
   r['director_detail_comparison']='same_normalized_name' if titlekey(r['director'])==titlekey(d['director']) else 'name_variant_or_different_credit_review'
 r['feature_text_audited']=' '.join([r['genres_combined'].replace('|',' '),r['overview_clean'],r['looktv_keywords'].replace(';',' '),r['director'].replace('|',' '),r['cast'].replace('|',' ')])
 if r['description_screening_status']=='review':review.append(r)
 else:good.append(r)
save('master_movies_audited.csv',R)
save('recommendation_catalog.csv',good,list(R[0]))
save('description_review_queue.csv',review,list(R[0]))
q={'detail_records':len(D),'detail_success':sum(not d['error'] for d in D.values()),'casts_added':casts,'directors_added':directors,
 'master_rows_with_public_keywords':keywords,'source_year_or_plot_conflicts':source_conflicts,
 'recommendation_catalog_rows':len(good),'review_rows':len(review)}
(OUT/'audit/detail_enrichment_summary.json').write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(q,indent=2))
