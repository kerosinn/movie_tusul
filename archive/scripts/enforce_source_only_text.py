"""Honor the user's source-text-only rule; remove the earlier assistant paraphrase."""
import json
from collect_dataset import OUT,save
from prepare_dataset import read
QUOTE='They must solve the mystery and break the curse before it completely consumes everything in its path.'
URL='https://www.miramax.com/movie/Cursed/'
R=read('master_movies_audited.csv');changes=[]
for r in R:
 r['description_text_origin']=r.get('description_text_origin','published_source_text')
 if r['movie_id']!='looktv:69780':continue
 r['overview_clean']=QUOTE;r['overview_best_available']=QUOTE;r['overview_correction_source']=URL;r['overview_best_source']=URL
 r['description_text_origin']='verbatim_source_excerpt_not_full_synopsis'
 reasons=set(filter(None,r['description_review_reasons'].split('|')));reasons.add('limited_verbatim_source_excerpt')
 r['description_review_reasons']='|'.join(sorted(reasons));r['description_screening_status']='review'
 r['feature_text_audited']=' '.join([r['genres_combined'].replace('|',' '),QUOTE,r.get('looktv_keywords','').replace(';',' '),r['director'].replace('|',' '),r['cast'].replace('|',' ')])
 changes.append({'movie_id':r['movie_id'],'action':'removed_assistant_mongolian_paraphrase','replacement':'verbatim_short_primary_source_excerpt','source_url':URL,'full_synopsis_claimed':False})
save('master_movies_audited.csv',R)
save('recommendation_catalog.csv',[r for r in R if r['description_screening_status']=='passes_basic_screen_not_semantically_verified'],list(R[0]))
save('description_review_queue.csv',[r for r in R if r['description_screening_status']=='review'],list(R[0]))
(OUT/'audit/source_only_text_policy.json').write_text(json.dumps({'policy':'No generated, inferred or translated plot descriptions. Published source text only, with attribution.','changes':changes},indent=2),encoding='utf-8')
print('Source-only policy enforced; earlier Cursed paraphrase removed.')
