"""Keep source-supported additions separate when title/identity ambiguity remains."""
import csv,difflib,json,collections,re,hashlib
from collect_dataset import OUT,save
from prepare_dataset import read
from match_imdb import titlekey
master=read('master_movies.csv');bykey=collections.defaultdict(list)
for m in master:bykey[titlekey(m['title'])].append(m)
keys=list(bykey);rows=[]
for r in read('mongolkino_feature_details.csv'):
 if r['match_status']!='not_matched_by_title_candidate_missing':continue
 key=titlekey(r['normalized_title']);close=difflib.get_close_matches(key,keys,n=3,cutoff=.8)
 possible=[m for k in close for m in bykey[k] if m['year']==r['year'] or not m['year'] or not r['year']]
 multipart=bool(re.search(r'\d\s*[,–-]\s*\d|[12345].*анги',r['normalized_title']))
 status='identity_review_similar_title' if possible else 'multipart_or_aggregate_review' if multipart else 'new_source_record_not_matched_by_title'
 rows.append({'candidate_id':'mongolkino:'+hashlib.sha256(r['source_url'].encode()).hexdigest()[:12],
  'title':r['normalized_title'],'year':r['year'],'catalog_group':'mongolian','director':r['director'],
  'overview':r['overview'],'genres':'','source_url':r['source_url'],'source_category':r['category'],
  'inclusion_status':status,'similar_existing_ids':'|'.join(m['movie_id'] for m in possible),
  'plot_status':'explicit_primary_source_plot' if r['overview'] else 'plot_not_extracted'})
save('additional_mongolian_candidates.csv',rows)
summary={'candidates':len(rows),'status':dict(collections.Counter(r['inclusion_status'] for r in rows)),
 'with_explicit_plot':sum(bool(r['overview']) for r in rows),'plots_80plus':sum(len(r['overview'])>=80 for r in rows),
 'note':'Not automatically inserted into the canonical catalogue; alternate names and multipart works require review.'}
(OUT/'audit/archive_comparison_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
