"""Fill non-synopses from exact-title/year primary archive matches, retaining originals."""
import collections,hashlib,json,re
from collect_dataset import OUT,save
from prepare_dataset import read
from match_imdb import titlekey
R=read('master_movies_audited.csv');archives=collections.defaultdict(list)
for a in read('mongolkino_feature_details.csv'):archives[(titlekey(a['normalized_title']),a['year'])].append(a)
changes=[];sources=read('master_sources.csv')
for r in R:
 r['description_fill_status']=r.get('description_fill_status','')
 r['description_scope']=r.get('description_scope','single_catalogue_record')
 r['verified_plot_source']=r.get('verified_plot_source','')
 poor=len(r['overview_clean'].strip())<80 or 'missing_or_non_plot_text' in r['description_review_reasons']
 if not poor:continue
 aa=[a for a in archives.get((titlekey(r['title']),r['year']),[]) if len(a['overview'])>=80]
 if len(aa)!=1:continue
 a=aa[0];plot=re.split(r'Зохиогч\s*[-–]',a['overview'])[0].strip()
 if len(plot)<80:continue
 before=r['overview_clean'];r['overview_clean']=plot;r['overview_correction_source']=a['source_url']
 r['description_fill_status']='primary_archive_explicit_plot_exact_title_year'
 r['verified_plot_source']=a['source_url']
 reasons=[x for x in r['description_review_reasons'].split('|') if x and x not in ['missing_or_non_plot_text','limited_plot_detail']]
 if r['movie_id']=='kinosan:2563':
  r['description_scope']='whole_three_part_work_1970_1973';reasons.append('archive_multipart_scope_review')
 r['description_review_reasons']='|'.join(sorted(set(reasons)))
 r['description_screening_status']='review' if reasons else 'passes_basic_screen_not_semantically_verified'
 r['feature_text_audited']=' '.join([r['genres_combined'].replace('|',' '),r['overview_clean'],r.get('looktv_keywords','').replace(';',' '),r['director'].replace('|',' '),r['cast'].replace('|',' ')])
 changes.append({'movie_id':r['movie_id'],'title':r['title'],'year':r['year'],'old_text':before,'old_chars':len(before),'new_chars':len(plot),'source_url':a['source_url'],'scope':r['description_scope'],'status':r['description_fill_status']})
 sid='mongolkino_archive:'+hashlib.sha256(a['source_url'].encode()).hexdigest()[:12]
 if not any(s['movie_id']==r['movie_id'] and s['source_url']==a['source_url'] for s in sources):sources.append({'movie_id':r['movie_id'],'source_id':sid,'title':r['title'],'year':r['year'],'source_url':a['source_url']})
save('master_movies_audited.csv',R)
save('recommendation_catalog.csv',[r for r in R if r['description_screening_status']=='passes_basic_screen_not_semantically_verified'],list(R[0]))
save('description_review_queue.csv',[r for r in R if r['description_screening_status']=='review'],list(R[0]))
save('master_sources.csv',sources)
if changes:save('description_fill_changes.csv',changes)
summary={'filled':sum(bool(r['description_fill_status']) for r in R),'filled_titles':[{'movie_id':r['movie_id'],'title':r['title'],'year':r['year'],'source':r['verified_plot_source'],'scope':r['description_scope']} for r in R if r['description_fill_status']],
 'recommendation_rows':sum(r['description_screening_status']=='passes_basic_screen_not_semantically_verified' for r in R),
 'review_rows':sum(r['description_screening_status']=='review' for r in R),'note':'Original overview_raw retained; multipart scope is explicitly held for review.'}
(OUT/'audit/description_fill_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
