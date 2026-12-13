"""Attach independently published primary plot text with explicit source/identity scope."""
import collections,hashlib,re,json
from collect_dataset import OUT,save
from prepare_dataset import read
from match_imdb import titlekey
R=read('master_movies_audited.csv');idx=collections.defaultdict(list)
for a in read('mongolkino_feature_details.csv'):
 if a['overview']:idx[(titlekey(a['normalized_title']),a['year'])].append(a)
sources=read('master_sources.csv');attached=0
for r in R:
 r['overview_primary_archive']='';r['primary_archive_url']='';r['primary_archive_match_status']='not_matched'
 r['overview_best_available']=r['overview_clean'];r['overview_best_source']=r['overview_correction_source'] or r['overview_source']
 aa=idx.get((titlekey(r['title']),r['year']),[])
 if len(aa)==1:
  a=aa[0];plot=re.split(r'Зохиогч\s*[-–]',a['overview'])[0].strip()
  if len(plot)>=80:
   attached+=1;r['overview_primary_archive']=plot;r['primary_archive_url']=a['source_url']
   r['primary_archive_match_status']='exact_title_year_primary_archive_record'
   r['overview_best_available']=plot;r['overview_best_source']=a['source_url']
   sid='mongolkino_archive:'+hashlib.sha256(a['source_url'].encode()).hexdigest()[:12]
   if not any(s['movie_id']==r['movie_id'] and s['source_url']==a['source_url'] for s in sources):sources.append({'movie_id':r['movie_id'],'source_id':sid,'title':r['title'],'year':r['year'],'source_url':a['source_url']})
 r['feature_text_audited']=' '.join([r['genres_combined'].replace('|',' '),r['overview_best_available'],r.get('looktv_keywords','').replace(';',' '),r['director'].replace('|',' '),r['cast'].replace('|',' ')])
save('master_movies_audited.csv',R);save('master_sources.csv',sources)
save('recommendation_catalog.csv',[r for r in R if r['description_screening_status']=='passes_basic_screen_not_semantically_verified'],list(R[0]))
save('description_review_queue.csv',[r for r in R if r['description_screening_status']=='review'],list(R[0]))
(OUT/'audit/primary_evidence_attachment.json').write_text(json.dumps({'attached_primary_plot_records':attached,'identity_basis':'exact_title_year','policy':'raw text retained; primary plot is separately attributed; multipart scope remains under review.'},indent=2),encoding='utf-8')
print('Attached primary archive plot evidence:',attached)
