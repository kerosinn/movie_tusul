"""Evidence ledger for every original catalogue row; never equate source match to plot truth."""
import collections,csv,hashlib,html,json,pathlib,re
from collect_dataset import OUT,RAW,save
from prepare_dataset import read
from match_imdb import titlekey
R=read('master_movies.csv');A={r['movie_id']:r for r in read('master_movies_audited.csv')}
F={r['movie_id']:r for r in read('audit/description_flags.csv')}
detail={r['looktv_id']:r for r in read('looktv_movie_details.csv')}
kin={r['kinosan_id']:r for r in read('kinosan_movies.csv')}
source_urls=collections.defaultdict(list)
for s in read('master_sources.csv'):source_urls[s['movie_id']].append(s['source_url'])
duprows=read('audit/exact_description_duplicates.csv');duplicate_ids={x['movie_id'] for x in duprows}
yearvariants={x['movie_id'] for x in read('same_title_year_variants.csv')}
imdbref={x['tconst']:x for x in read('imdb_title_candidates.csv')}
archive=collections.defaultdict(list)
for x in read('mongolkino_feature_details.csv'):archive[(titlekey(x['normalized_title']),x['year'])].append(x)
manual={
 'looktv:69780':('wrong_plot_confirmed_and_repaired','Cursed-ийн эх тайлбар Adventureland-ийнх байсан; Miramax-ийн албан ёсны synopsis-оор зассан.'),
 'looktv:69033':('independent_primary_plot_consistent','Adventureland-ийн ажлын парк дахь залуугийн тухай өгүүлэмж Miramax synopsis-той нийцсэн.'),
 'looktv:69524':('source_text_incomplete','The Accused-ийн тайлбар өгүүлбэрийн дундаас тасарсан; дэлгэрэнгүй API ч ижил текст буцаасан.'),
 'kinosan:270':('review_instead_of_plot','Ах дүүс: нүүр хувиргалт, жүжиглэлт, хэв маягийн тухай үнэлэлт давамгай; үйл явдлын мэдээлэл сул.'),
 'looktv:173741':('promotion_instead_of_plot','Death at a Funeral: дахин бүтээл болон үзэхийг уриалсан текст; гол үйл явдал дутуу.'),
 'looktv:57120':('background_only','The Mummy Returns: эртний Хилэнцийн хааны эхлэл давамгай; үндсэн орчин үеийн үйл явдал дутуу.'),
 'looktv:57835':('generic_plot','Дэгдээхий нас: хүүхдийн хүсэл мөрөөдлийн ерөнхий сэдэвтэй; үйл явдлын тодорхой мэдээлэл цөөн.'),
 'kinosan:2441':('manual_identity_correction','Баавгай болохсон: IMDb анхны он 2023, Kinosan локал он 2024; нэг он гэж хүчээр тааруулаагүй.'),
 'looktv:96376':('genre_loss_repaired','Coach Carter: IMDb Sport жанртай; combined genre талбарт Спортын нэмсэн.')}
sample={r['movie_id'] for r in read('audit/manual_review_sample.csv')}
field=['movie_id','title','year','catalog_group','source_ids','source_urls','detail_evidence_urls','looktv_detail_status','kinosan_detail_status','detail_year_check','detail_name_check',
 'overview_source_alignment','overview_chars','overview_words','overview_flags','script_profile',
 'imdb_id','imdb_identity_status','imdb_title_type','imdb_rating_status','imdb_vote_count','archive_plot_status',
 'normalized_plot_duplicate','same_title_year_variant','genres_combined','cast_present_after_enrichment','effective_overview_chars','effective_overview_source','description_fill_status',
 'semantic_review_status','manual_review_note_mn','recommendation_usage','review_reasons','audit_scope_note_mn']
rows=[]
def clean(t):return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',t or ''))).strip()
def script(t):return sum('\u0400'<=c<='\u04ff' for c in t)>sum(c.isascii() and c.isalpha() for c in t)
for r in R:
 sid=r['source_ids'].split('|');lookids=[s.split(':',1)[1] for s in sid if s.startswith('looktv:')];kinids=[s.split(':',1)[1] for s in sid if s.startswith('kinosan:')]
 ds=[detail[x] for x in lookids if x in detail]
 ls='no_looktv_source' if not lookids else 'all_public_details_read' if len(ds)==len(lookids) and not any(x['error'] for x in ds) else 'detail_unavailable_or_partial'
 ks='no_kinosan_source' if not kinids else 'all_details_read' if all(x in kin for x in kinids) else 'detail_missing'
 source=r['overview_source'];alignment='not_checked'
 if source.startswith('kinosan:'):
  d=kin.get(source.split(':',1)[1]);alignment='same_as_source_snapshot' if d and clean(r['overview'])==clean(d['overview']) else 'source_or_text_differs'
 elif source.startswith('looktv:'):
  d=detail.get(source.split(':',1)[1]);alignment='detail_unavailable' if not d or d['error'] else 'same_as_live_public_detail' if clean(r['overview'])==clean(d['overview']) else 'detail_text_differs_requires_review'
  if d and not d['error'] and alignment=='detail_text_differs_requires_review' and script(r['overview'])!=script(d['overview']):alignment='same_asset_plot_language_variant'
 elif not r['overview'] and ds and all(not re.search(r'\w',d['overview']) for d in ds if not d['error']):alignment='source_contains_only_punctuation_no_synopsis'
 ar=archive.get((titlekey(r['title']),r['year']),[])
 arc='no_exact_archive_match' if not ar else 'primary_archive_plot_available' if any(x['overview'] for x in ar) else 'archive_has_no_extracted_plot'
 semantic,note=manual.get(r['movie_id'],('sample_text_review_identity_not_fully_verified','Тайлбарын агуулгыг түүвэрт уншсан; киноны үйл явдлыг тусдаа эх сурвалжаар бүрэн баталгаажуулаагүй.') if r['movie_id'] in sample else ('not_independently_semantically_verified','Энэ мөрийн сюжетийг хөндлөнгийн эх сурвалжаар бүрэн баталгаажуулаагүй.'))
 a=A[r['movie_id']];f=F[r['movie_id']]
 if a.get('description_fill_status'):
  semantic='primary_archive_plot_added_exact_title_year'
  note='Дан нэр/сул тайлбарыг Монгол кино нэгтгэлийн explicit агуулгаар нөхсөн; эх URL хадгалсан. Хамрах хүрээ: '+a.get('description_scope','single_catalogue_record')
 rows.append({'movie_id':r['movie_id'],'title':r['title'],'year':r['year'],'catalog_group':r['catalog_group'],'source_ids':r['source_ids'],
 'source_urls':'|'.join(sorted(set(source_urls[r['movie_id']]))),'detail_evidence_urls':'|'.join(d['source_url'] for d in ds if not d['error']),
 'looktv_detail_status':ls,'kinosan_detail_status':ks,'overview_source_alignment':alignment,
 'detail_year_check':'no_looktv_detail' if not ds else 'catalog_year_missing' if not r['year'] else 'same_year' if all(str(d['year'])==r['year'] for d in ds if not d['error'] and d['year']) else 'year_difference_review',
 'detail_name_check':'no_looktv_detail' if not ds else 'same_normalized_name' if any(titlekey(d['title'])==titlekey(r['title']) for d in ds if not d['error']) else 'name_variant_same_asset_requires_alias_review',
 'overview_chars':f['char_count'],'overview_words':f['word_count'],'overview_flags':f['flags'],'script_profile':f['script_profile'],
 'imdb_id':a['imdb_id'],'imdb_identity_status':a['imdb_match_status'],'imdb_title_type':imdbref.get(a['imdb_id'],{}).get('titleType',''),
 'imdb_rating_status':'aggregate_available' if a['imdb_average_rating'] else 'not_linked_or_no_published_aggregate_not_zero',
 'imdb_vote_count':a['imdb_num_votes'],'archive_plot_status':arc,'semantic_review_status':semantic,'manual_review_note_mn':note,
 'normalized_plot_duplicate':r['movie_id'] in duplicate_ids,'same_title_year_variant':r['movie_id'] in yearvariants,
 'genres_combined':a['genres_combined'],'cast_present_after_enrichment':bool(a['cast']),
 'effective_overview_chars':len(a.get('overview_best_available',a['overview_clean'])),'effective_overview_source':a.get('overview_best_source',a['overview_correction_source'] or a['overview_source']),'description_fill_status':a.get('description_fill_status',''),
 'recommendation_usage':'classification_only_age_metadata_no_plot_training' if a['description_screening_status']=='metadata_only_no_plot_required_user_21plus' else 'hold_for_review' if a['description_screening_status']=='review' or alignment=='detail_text_differs_requires_review' else 'basic_screen_passed_semantics_not_fully_verified',
 'review_reasons':a['description_review_reasons'],'audit_scope_note_mn':'Бүтцийн болон эх сурвалжийн metadata шалгалт; бүх киноны үйл явдлыг гараар баталсан гэсэн үг биш.'})
save('row_by_row_audit.csv',rows,field)
summary={'total_rows':len(rows),'unique_movie_ids':len({r['movie_id'] for r in rows}),
 'looktv_detail_rows_in_file':len(detail),'looktv_detail_success':sum(not r['error'] for r in detail.values()),
 'source_alignment':dict(collections.Counter(r['overview_source_alignment'] for r in rows)),
 'usage_decisions':dict(collections.Counter(r['recommendation_usage'] for r in rows)),
 'semantic_status':dict(collections.Counter(r['semantic_review_status'] for r in rows)),
 'limitations':'All rows audited structurally; external semantic truth not independently verified for all rows.'}
assert len(rows)==len(R)==len({r['movie_id'] for r in rows})
(OUT/'audit/row_by_row_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
