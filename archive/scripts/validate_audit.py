"""Validate every-row audit coverage and specific evidence-backed repairs."""
import json,sqlite3
from collect_dataset import OUT
from prepare_dataset import read
raw=read('master_movies.csv');aud=read('master_movies_audited.csv');ledger=read('row_by_row_audit.csv');details=read('looktv_movie_details.csv')
ready=read('recommendation_catalog.csv');lookup={r['movie_id']:r for r in aud};checks=[]
def check(n,v):assert v,n;checks.append({'check':n,'passed':True})
ids={r['movie_id'] for r in raw}
check('Every original movie has exactly one audited record',len(aud)==len(ids) and {r['movie_id'] for r in aud}==ids)
check('Every original movie has exactly one row audit',len(ledger)==len(ids) and {r['movie_id'] for r in ledger}==ids)
expected={r['looktv_id'] for r in read('looktv_catalog.csv') if r['content_type']=='movie'}
check('Every LookTV movie detail request has an explicit result',len(details)==len(expected) and {r['looktv_id'] for r in details}==expected)
check('Raw descriptions preserved',all(lookup[r['movie_id']]['overview_raw']==r['overview'] for r in raw))
check('Cursed wrong plot repaired with primary source',lookup['looktv:69780']['overview_clean']!=lookup['looktv:69780']['overview_raw'] and lookup['looktv:69780']['overview_correction_source']=='https://www.miramax.com/movie/Cursed/')
check('Coach Carter retains IMDb sports genre','Спортын' in lookup['looktv:96376']['genres_combined'])
check('Baavgai alias identity keeps separate local/original years',lookup['kinosan:2441']['year']=='2024' and lookup['kinosan:2441']['original_release_year']=='2023' and lookup['kinosan:2441']['imdb_id']=='tt21605226')
check('No held record leaks into screened recommendation CSV',all(r['description_screening_status']=='passes_basic_screen_not_semantically_verified' for r in ready))
check('Every audit row has source URL evidence',all(r['source_urls'] for r in ledger))
check('IMDb missing aggregates not converted into zero',all(not r['imdb_average_rating'] or float(r['imdb_average_rating'])>0 for r in aud))
check('Video detail fetch errors remain explicit',all((r['error'] or r['source_url'] and r['title']) for r in details))
meta=[r for r in aud if r['description_screening_status']=='metadata_only_no_plot_required_user_21plus']
if meta:
 check('Classification-only rows have source age attribution',len(meta)==164 and all(r['age_rating_label']=='21+' and r['age_metadata_source'] for r in meta))
 check('No fabricated plot or plot-training inclusion for classification-only rows',all(not r['overview_best_available'] and r['plot_retrieval_allowed']=='false' for r in meta) and not ({r['movie_id'] for r in meta}&{r['movie_id'] for r in ready}))
 check('Earlier assistant paraphrase removed from active Cursed text',lookup['looktv:69780']['description_text_origin']=='verbatim_source_excerpt_not_full_synopsis' and lookup['looktv:69780']['description_screening_status']=='review')
filled=[r for r in aud if r.get('description_fill_status')]
if filled:
 check('Archive-filled descriptions have usable text and primary attribution',all(len(r['overview_clean'])>=80 and r['verified_plot_source'].startswith('https://mongol-kino.mn/uranbuteel/') for r in filled))
 check('Multipart archive synopsis is held for scope review',lookup['kinosan:2563']['description_scope']=='whole_three_part_work_1970_1973' and lookup['kinosan:2563']['description_screening_status']=='review')
 check('Best-available primary plots retain explicit source URLs',all(not r.get('overview_primary_archive') or r['primary_archive_url'] and r['overview_best_source']==r['primary_archive_url'] for r in aud))
con=sqlite3.connect(OUT/'movie_dataset_audited.sqlite')
check('Audited SQLite integrity passes',con.execute('PRAGMA integrity_check').fetchone()[0]=='ok' and not con.execute('PRAGMA foreign_key_check').fetchall())
check('SQLite screened view reconciles',con.execute('SELECT COUNT(*) FROM recommended_movies').fetchone()[0]==len(ready));con.close()
(OUT/'audit/final_validation.json').write_text(json.dumps({'checks':checks,'passed':len(checks),'scope':'Structural/source reconciliation; not universal independent plot truth verification.'},indent=2),encoding='utf-8')
print('Passed',len(checks),'audit export checks.')
