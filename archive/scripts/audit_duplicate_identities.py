"""Find same-asset/IMDb/title identities and separate them from plausible remakes."""
import collections,json,pathlib,re,csv,difflib
from collect_dataset import OUT,RAW,save
from prepare_dataset import read
from match_imdb import titlekey
catalog='master_movies_audited.csv' if (OUT/'master_movies_audited.csv').exists() else 'master_movies.csv'
R=read(catalog);assetmap={}
for p in RAW.glob('*.json'):
 try:
  d=json.loads(p.read_text(encoding='utf-8'))
  if isinstance(d.get('response'),list):
   for x in d['response']:
    if isinstance(x,dict) and x.get('responseElementType')=='Video' and x.get('assetExternalId'):assetmap[str(x['id'])]=x['assetExternalId']
 except (ValueError,KeyError):pass
save('looktv_asset_mapping.csv',[{'looktv_id':k,'asset_external_id':v} for k,v in sorted(assetmap.items())])
assets=collections.defaultdict(dict);imdb=collections.defaultdict(dict);titles=collections.defaultdict(list)
for r in R:
 titles[titlekey(r['title'])].append(r)
 if r['imdb_id']:imdb[r['imdb_id']][r['movie_id']]=r
 for sid in r['source_ids'].split('|'):
  if sid.startswith('looktv:') and sid[7:] in assetmap:assets[assetmap[sid[7:]]][r['movie_id']]=r
rows=[]
for kind,mapping in [('same_looktv_asset',assets),('same_imdb_id_candidate',imdb)]:
 for identity,rr in mapping.items():
  if len(rr)>1:
   for r in rr.values():rows.append({'identity_type':kind,'identity':identity,'group_size':len(rr),'movie_id':r['movie_id'],'title':r['title'],'year':r['year'],'action':'review_same_work_versions_or_identity_mismatch'})
save('duplicate_identity_review.csv',rows,['identity_type','identity','group_size','movie_id','title','year','action'])
yearvariants=[]
for title,rr in titles.items():
 if len(rr)>1:
  for r in rr:yearvariants.append({'title_key':title,'movie_id':r['movie_id'],'title':r['title'],'year':r['year'],'reason':'same_title_different_or_missing_year_may_be_remake_or_local_release'})
save('same_title_year_variants.csv',yearvariants,['title_key','movie_id','title','year','reason'])
summary={'checked_catalog':catalog,'same_looktv_asset_groups':sum(len(v)>1 for v in assets.values()),
 'same_looktv_asset_canonical_rows':sum(len(v) for v in assets.values() if len(v)>1),
 'same_imdb_id_candidate_groups':sum(len(v)>1 for v in imdb.values()),
 'same_imdb_id_candidate_rows':sum(len(v) for v in imdb.values() if len(v)>1),
 'same_normalized_title_groups':sum(len(v)>1 for v in titles.values()),'same_title_rows':len(yearvariants),
 'caution':'Repeated IMDb IDs are candidate links and may expose wrong matching; different years may be remakes, not duplicates.'}
(OUT/'audit/duplicate_identity_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
print('EXAMPLES',json.dumps(rows[:10],ensure_ascii=False))
