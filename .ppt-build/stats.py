import csv,json,collections
from pathlib import Path
p=Path('data/processed')
for f in ['master_movies_audited.csv','recommendation_catalog.csv','row_by_row_audit.csv','ratings_movielens_matched.csv']:
 r=list(csv.DictReader(open(p/f,encoding='utf-8-sig')))
 print(f,len(r));print('columns',list(r[0]))
 if f=='row_by_row_audit.csv':
  for k in r[0]:
   if 'status' in k or 'decision' in k:print(k,collections.Counter(x[k] for x in r).most_common(12))
 if f=='ratings_movielens_matched.csv':
  for k in r[0]:
   if 'user' in k.lower() or 'movie' in k.lower():print(k,len(set(x[k] for x in r)))
