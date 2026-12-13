"""Compare every exact title/year primary archive synopsis with the audited catalogue."""
import collections,json,re,html
from collect_dataset import OUT,save
from prepare_dataset import read
from match_imdb import titlekey
index=collections.defaultdict(list)
for a in read('mongolkino_feature_details.csv'):
 if a['overview']:index[(titlekey(a['normalized_title']),a['year'])].append(a)
def words(t):return re.findall(r'\w+',html.unescape(t).casefold())
rows=[]
for m in read('master_movies_audited.csv'):
 aa=index.get((titlekey(m['title']),m['year']),[])
 if not aa:continue
 for a in aa:
  p=re.split(r'Зохиогч\s*[-–]',a['overview'])[0].strip();x,y=words(m['overview_clean']),words(p)
  sx,sy=set(x),set(y);overlap=len(sx&sy)/len(sx|sy) if sx|sy else 0
  status='same_standardized_text' if x==y else 'source_plot_used_with_scope_recorded' if m.get('verified_plot_source')==a['source_url'] else 'different_wording_requires_content_review'
  rows.append({'movie_id':m['movie_id'],'title':m['title'],'year':m['year'],'comparison_status':status,
   'word_set_jaccard':round(overlap,4),'dataset_overview':m['overview_clean'],'primary_overview':p,
   'primary_url':a['source_url'],'scope':m.get('description_scope','single_catalogue_record')})
save('primary_plot_comparison.csv',rows)
q={'matched_canonical_records':len({r['movie_id'] for r in rows}),'pairs':len(rows),'status':dict(collections.Counter(r['comparison_status'] for r in rows)),
 'note':'Text overlap is a lexical measure, not a semantic confidence score. Different wording is not automatically an error.'}
(OUT/'audit/primary_plot_comparison_summary.json').write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(q,ensure_ascii=False,indent=2))
print(json.dumps([{k:r[k] for k in ['title','word_set_jaccard','dataset_overview','primary_overview']} for r in rows if r['comparison_status']=='different_wording_requires_content_review'][:8],ensure_ascii=False))
