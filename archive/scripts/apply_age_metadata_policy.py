"""Keep selected 21+ rows as factual classification-only metadata, without invented plots."""
import re,json,collections
from collect_dataset import OUT,save
from prepare_dataset import read
R=read('master_movies_audited.csv');look={r['looktv_id']:r for r in read('looktv_catalog.csv')}
details={r['looktv_id']:r for r in read('looktv_movie_details.csv')}
membership=collections.defaultdict(set)
for x in read('looktv_category_membership.csv'):membership[x['looktv_id']].add(x['category_label'])
selected=[]
for r in R:
 r['age_rating_numeric']='';r['age_rating_label']=r['age_rating_raw'];r['age_metadata_source']=''
 r['description_requirement']=r.get('description_requirement','source_synopsis_for_plot_search')
 r['plot_retrieval_allowed']='true' if r['description_screening_status']=='passes_basic_screen_not_semantically_verified' else 'false'
 m=re.fullmatch(r'(\d+)\+',r['age_rating_raw'].strip())
 if m:r['age_rating_numeric']=m[1]
 text=r.get('overview_best_available',r['overview_clean'])
 if re.search(r'\w',text):continue
 ids=[s.split(':',1)[1] for s in r['source_ids'].split('|') if s.startswith('looktv:')]
 eligible=[mid for mid in ids if look[mid]['age_rating_raw']=='21+' and 'Насанд хүрэгчдийн' in membership[mid]]
 if not eligible:continue
 mid=eligible[0]
 r['original_missing_description_kind']=r.get('original_missing_description_kind') or ('empty' if not text.strip() else 'punctuation_only')
 r['age_rating_numeric']='21';r['age_rating_label']='21+';r['age_metadata_source']=details[mid]['source_url']
 r['source_catalog_section']='Насанд хүрэгчдийн'
 r['description_requirement']='not_required_user_decision_21plus_metadata_only'
 r['overview_best_available']='';r['overview_clean']='';r['plot_retrieval_allowed']='false'
 r['description_screening_status']='metadata_only_no_plot_required_user_21plus'
 r['source_year_status']='suspected_placeholder_requires_confirmation' if r['year']=='1900' else 'as_reported_by_source'
 # Do not create a narrative from title, genre, age rating, or package membership.
 r['feature_text_audited']=''
 selected.append(r)
# Uniform columns for all CSV records.
all_fields=list(dict.fromkeys(k for r in R for k in r))
for r in R:
 for k in all_fields:r.setdefault(k,'')
save('master_movies_audited.csv',R,all_fields)
save('age21_classification_only.csv',selected,all_fields)
save('recommendation_catalog.csv',[r for r in R if r['description_screening_status']=='passes_basic_screen_not_semantically_verified'],all_fields)
save('description_review_queue.csv',[r for r in R if r['description_screening_status']=='review'],all_fields)
q={'classification_only_rows':len(selected),'original_description_kind':dict(collections.Counter(r['original_missing_description_kind'] for r in selected)),
 'source_age_rating':'21+','source_section':'Насанд хүрэгчдийн','suspected_year_1900':sum(r['year']=='1900' for r in selected),
 'descriptions_written':0,'plot_search_training_included':0,'decision':'User explicitly chose classification-only metadata; no synopsis search or fabrication for these rows.',
 'dataset_status_counts':dict(collections.Counter(r['description_screening_status'] for r in R))}
(OUT/'audit/age21_metadata_policy.json').write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(q,ensure_ascii=False,indent=2))
