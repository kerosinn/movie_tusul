"""Preserve raw metadata and produce a conservative description-screened derivative."""
import collections,csv,html,json,re
from collect_dataset import OUT,save
from prepare_dataset import read
from build_master import gs
from match_imdb import titlekey
R=read('master_movies.csv');flags=read('audit/description_flags.csv');F={r['movie_id']:r for r in flags}
dup={r['movie_id'] for r in read('audit/exact_description_duplicates.csv')}
reference={r['tconst']:r for r in read('imdb_title_candidates.csv')}
bytitle=collections.defaultdict(dict)
for x in reference.values():
 for t in [x['primaryTitle'],x['originalTitle']]:bytitle[(titlekey(t),x['startYear'])][x['tconst']]=x
ratings={r['tconst']:r for r in read('imdb_ratings_subset.csv')}
changes=[];allrows=[];accepted=[];queue=[]
identity_review={r['movie_id'] for r in read('master_review_queue.csv')}
for r in R:
 out=dict(r);out['overview_raw']=r['overview'];out['genres_raw']=r['genres'];out['audit_flags']=F[r['movie_id']]['flags']
 out['overview_clean']=html.unescape(r['overview']).strip();out['overview_correction_source']=''
 out['genres_imdb']='';out['genres_combined']=r['genres']
 out['imdb_candidate_review']=''
 candidates=list(bytitle.get((titlekey(r['title']),r['year']),{}).values())
 if not out['imdb_id'] and len(candidates)==1:
  candidate=candidates[0]
  runtime_ok=not r['runtime_minutes'] or not candidate['runtimeMinutes'] or abs(float(r['runtime_minutes'])-float(candidate['runtimeMinutes']))<=15
  if runtime_ok:
   out['imdb_id']=candidate['tconst'];out['imdb_match_status']='unique_title_year_candidate_including_direct_to_video'
   changes.append({'movie_id':r['movie_id'],'field':'imdb_id','action':'include_feature_length_direct_to_video_in_reference_matching','source':'imdb:'+out['imdb_id']})
  else:out['imdb_candidate_review']='runtime_conflict_new_reference_candidate'
 elif len(candidates)>1:out['imdb_candidate_review']='multiple_title_year_candidates_after_including_video_type'
 if out['imdb_id'] in reference:
  ig=gs(reference[out['imdb_id']]['genres']);out['genres_imdb']=ig
  out['genres_combined']='|'.join(sorted(set(filter(None,(r['genres']+'|'+ig).split('|')))))
  if out['genres_combined']!=r['genres']:changes.append({'movie_id':r['movie_id'],'field':'genres_combined','action':'union_of_catalog_and_imdb_genres','source':'imdb:'+out['imdb_id']})
 if r['movie_id']=='looktv:69780':
  out['overview_clean']='They must solve the mystery and break the curse before it completely consumes everything in its path.'
  out['overview_correction_source']='https://www.miramax.com/movie/Cursed/'
  changes.append({'movie_id':r['movie_id'],'field':'overview_clean','action':'verbatim_short_primary_source_excerpt_no_generated_paraphrase','source':out['overview_correction_source']})
 if r['movie_id']=='kinosan:2441':
  out['imdb_id']='tt21605226';out['imdb_match_status']='manual_alias_and_plot_verified_local_year_2024_original_year_2023'
  out['original_release_year']='2023'
  changes.append({'movie_id':r['movie_id'],'field':'imdb_id','action':'verified_original_title_Baavgai_Bolohson_keep_local_year_2024','source':'https://www.imdb.com/title/tt21605226/'})
 else:out['original_release_year']=''
 if out['imdb_id'] in reference:
  out['genres_imdb']=gs(reference[out['imdb_id']]['genres'])
  out['genres_combined']='|'.join(sorted(set(filter(None,(r['genres']+'|'+out['genres_imdb']).split('|')))))
 if out['imdb_id'] in ratings:
  out['imdb_average_rating']=ratings[out['imdb_id']]['averageRating'];out['imdb_num_votes']=ratings[out['imdb_id']]['numVotes']
 out['non_film_cue']='true' if re.search(r'монгол тулгатны\s*100\s*эрхэм|нэвтрүүлэг|тоглолт',r['title'],re.I) else 'false'
 f=set(filter(None,out['audit_flags'].split('|')))
 reasons=[]
 if r['movie_id']=='looktv:69780':reasons.append('limited_verbatim_source_excerpt')
 if r['movie_id'] in identity_review:reasons.append('identity_or_metadata_conflict_review')
 if out['imdb_candidate_review']:reasons.append('imdb_candidate_review')
 if f&{'missing','under_20_chars','title_only','punctuation_or_number_only','placeholder_phrase'}:reasons.append('missing_or_non_plot_text')
 if 'limited_detail_under80chars_or12words' in f:reasons.append('limited_plot_detail')
 if r['movie_id'] in dup and r['movie_id'] not in ['looktv:69780','looktv:69033']:reasons.append('duplicate_plot_requires_identity_review')
 if out['non_film_cue']=='true':reasons.append('non_film_title_cue')
 if 'catalogue_or_marketing_text' in f:reasons.append('catalogue_text_review')
 out['description_screening_status']='review' if reasons else 'passes_basic_screen_not_semantically_verified'
 out['description_review_reasons']='|'.join(reasons)
 out['feature_text_audited']=' '.join([out['genres_combined'].replace('|',' '),out['overview_clean'],out['director'].replace('|',' '),out['cast'].replace('|',' ')])
 allrows.append(out)
 if reasons:queue.append(out)
 else:accepted.append(out)
save('master_movies_audited.csv',allrows)
save('recommendation_catalog.csv',accepted,list(allrows[0]))
save('description_review_queue.csv',queue,list(allrows[0]))
save('audit_changes.csv',changes,['movie_id','field','action','source'])
summary={'original_records':len(R),'basic_screen_passed':len(accepted),'review_records':len(queue),'non_film_title_cues':sum(r['non_film_cue']=='true' for r in allrows),
 'genre_union_changed_records':sum(r['genres_combined']!=r['genres_raw'] for r in allrows),
 'imdb_mongolian_ratings_before':sum(r['catalog_group']=='mongolian' and bool(r['imdb_average_rating']) for r in R),
 'imdb_mongolian_ratings_after_manual_fix':sum(r['catalog_group']=='mongolian' and bool(r['imdb_average_rating']) for r in allrows),
 'limitation':'Basic structural screening and selected manual repairs; not a claim that every synopsis is correct or complete.'}
(OUT/'audit/repair_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
