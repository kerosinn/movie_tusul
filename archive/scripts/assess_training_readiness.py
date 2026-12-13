"""Inspect recommendation features and supervision without modifying the dataset."""
import collections,json,re,statistics
from collect_dataset import OUT,save
from prepare_dataset import read
R=read('master_movies_audited.csv');ready=[r for r in R if r['description_screening_status']=='passes_basic_screen_not_semantically_verified']
def tokens(t):return re.findall(r'[^\W\d_]+',t.casefold())
fields=['title','year','production_countries','genres_combined','overview_best_available','director','cast','runtime_minutes','age_rating_raw','imdb_average_rating','looktv_keywords','feature_text_audited']
def profile(rr):
 texts=[r['overview_best_available'] for r in rr];norm=[' '.join(tokens(t)) for t in texts]
 dup=collections.Counter(t for t in norm if t)
 return {'rows':len(rr),'missing':{f:sum(not r.get(f,'').strip() for r in rr) for f in fields},'plots_under80_characters':sum(0<len(t)<80 for t in texts),'plots_under12_words':sum(bool(t) and len(tokens(t))<12 for t in texts),'plot_length_median':statistics.median(map(len,texts)) if texts else 0,'duplicate_nonempty_plot_groups':sum(n>1 for n in dup.values()),'rows_sharing_nonempty_plot':sum(n for n in dup.values() if n>1),'latin_dominant_plots':sum(sum(c.isascii() and c.isalpha() for c in t)>sum('\u0400'<=c<='\u04ff' for c in t) for t in texts),'non_film_cue_rows':sum(r['non_film_cue'].lower()=='true' for r in rr)}
ratings=read('ratings_movielens_matched.csv');own=read('ratings.csv')
lookup={r['movie_id']:r for r in R};counts=collections.Counter(r['movie_id'] for r in ratings)
ratinggroups=collections.Counter(lookup[r['movie_id']]['catalog_group'] for r in ratings if r['movie_id'] in lookup)
genres=collections.Counter(g.strip() for r in R for g in r['genres_combined'].split('|') if g.strip())
issues=[]
for r in R:
 f=[]
 if r['year']=='1900':f.append('suspected_placeholder_year')
 if r['production_countries'] and r['catalog_group']=='unknown':f.append('country_present_group_unknown')
 if r['runtime_minutes']:
  try:
   if not 10<=float(r['runtime_minutes'])<=600:f.append('runtime_outside_10_600_review')
  except ValueError:f.append('invalid_runtime_number')
 if r['description_screening_status']=='passes_basic_screen_not_semantically_verified' and not r['feature_text_audited'].strip():f.append('screen_passed_feature_empty')
 if f:issues.append({'movie_id':r['movie_id'],'title':r['title'],'issues':'|'.join(f),'year':r['year'],'runtime_minutes':r['runtime_minutes']})
duplicates={}
for key in ['movie_id','imdb_id']:
 c=collections.Counter(r[key] for r in R if r[key]);duplicates[key]={'duplicate_keys':sum(n>1 for n in c.values()),'affected_rows':sum(n for n in c.values() if n>1)}
result={'catalog':profile(R),'screened':profile(ready),'status':dict(collections.Counter(r['description_screening_status'] for r in R)),'groups':{g:profile([r for r in R if r['catalog_group']==g]) for g in ['mongolian','foreign','unknown']},'screened_groups':dict(collections.Counter(r['catalog_group'] for r in ready)),'duplicate_identifiers':duplicates,'movielens':{'ratings':len(ratings),'users':len({r['user_id'] for r in ratings}),'movies':len(counts),'ratings_by_group':dict(ratinggroups),'movies_with_5plus_ratings':sum(n>=5 for n in counts.values()),'movies_with_20plus_ratings':sum(n>=20 for n in counts.values()),'orphan_ratings':sum(r['movie_id'] not in lookup for r in ratings)},'own_ratings_rows':len(own),'genre_vocabulary':dict(genres.most_common()),'rule_flags':dict(collections.Counter(x for r in issues for x in r['issues'].split('|'))),'missing_task_features':[f for f in ['themes','mood','setting','target_audience','original_language','query_text','relevance_label','split'] if f not in R[0]],'model_performance':'Not measured: no held-out labelled natural-language movie relevance benchmark; no model trained by this audit.'}
save('audit/training_readiness_row_flags.csv',issues,['movie_id','title','issues','year','runtime_minutes'])
(OUT/'audit/training_readiness.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ['groups','genre_vocabulary']},ensure_ascii=False,indent=2))
print('Group summary',json.dumps({g:{'rows':x['rows'],'missing_country':x['missing']['production_countries'],'missing_genre':x['missing']['genres_combined'],'short_plot':x['plots_under80_characters'],'missing_plot':x['missing']['overview_best_available']} for g,x in result['groups'].items()},ensure_ascii=False))
print('Genres',json.dumps(list(genres.most_common(25)),ensure_ascii=False))
