"""Source-count, integrity, reference-value and grouping checks for the actual export."""
import collections,json,sqlite3
from collect_dataset import OUT
from prepare_dataset import read
from match_imdb import titlekey
movies=read('master_movies.csv');sources=read('master_sources.csv');ratings=read('ratings_movielens_matched.csv')
index=read('kinosan_index.csv');kin=read('kinosan_movies.csv');look=read('looktv_catalog.csv')
checks=[]
def check(name,value):
 assert value,name
 checks.append({'check':name,'passed':True})
check('All discovered Kinosan IDs have a detail record',{r['kinosan_id'] for r in index}=={r['kinosan_id'] for r in kin})
check('Kinosan IDs are unique',len({r['kinosan_id'] for r in kin})==len(kin))
check('Canonical movie IDs are unique',len({r['movie_id'] for r in movies})==len(movies))
known=[(titlekey(r['title']),r['year']) for r in movies if r['year']]
check('Canonical normalized title/year keys have no remaining duplicates',len(set(known))==len(known))
base_sources=[r['source_id'] for r in sources if r['source_id'].startswith(('kinosan:','looktv:'))]
expected=len([r for r in kin if r['content_type_raw']=='movie'])+len([r for r in look if r['content_type']=='movie'])
check('Each source movie ID is assigned exactly once',len(set(base_sources))==len(base_sources)==expected)
ids={m['movie_id'] for m in movies}
check('All source and rating foreign keys resolve',all(r['movie_id'] in ids for r in sources+ratings))
check('MovieLens rating scale is valid',all(.5<=float(r['rating'])<=5 for r in ratings))
check('MovieLens users and source labels are explicit',all(r['user_id'].startswith('movielens:') and r['source']=='movielens_latest_small_2018' for r in ratings))
check('MovieLens user/movie pairs are unique',len({(r['user_id'],r['movie_id']) for r in ratings})==len(ratings))
ref={x['tconst']:x for x in read('imdb_ratings_subset.csv')}
check('IMDb aggregate ratings exactly match downloaded reference',all(not r['imdb_average_rating'] or r['imdb_average_rating']==ref[r['imdb_id']]['averageRating'] and r['imdb_num_votes']==ref[r['imdb_id']]['numVotes'] for r in movies))
check('No guessed Netflix or Univision availability',all(r['on_netflix']=='unknown' and r['on_univision']=='unknown' for r in movies))
check('Subtitle tags are not movie genres',all('ХАДМАЛ' not in r['genres'] and 'ДУУ ОРУУЛАЛТТАЙ' not in r['genres'] for r in movies))
check('Wowkino bulk failures are disclosed',(OUT/'wowkino_unverified.csv').exists())
con=sqlite3.connect(OUT/'movie_dataset.sqlite')
check('SQLite integrity check passes',con.execute('PRAGMA integrity_check').fetchone()[0]=='ok')
check('SQLite foreign keys have no violations',not con.execute('PRAGMA foreign_key_check').fetchall())
check('SQLite counts reconcile with CSV',con.execute('SELECT COUNT(*) FROM movies').fetchone()[0]==len(movies) and con.execute('SELECT COUNT(*) FROM ratings_movielens').fetchone()[0]==len(ratings))
con.close()
(OUT/'validation.json').write_text(json.dumps({'checks':checks,'passed':len(checks),'limitations':'Automated structural/source reconciliation, not manual identity or content validation.'},indent=2),encoding='utf-8')
print('Passed',len(checks),'data integrity and source reconciliation checks.')
