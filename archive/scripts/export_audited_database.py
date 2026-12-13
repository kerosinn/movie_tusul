"""Export audited metadata and per-row evidence, retaining the original database."""
import sqlite3,pathlib,json
from collect_dataset import OUT
from prepare_dataset import read
path=OUT/'movie_dataset_audited.sqlite';tmp=OUT/'movie_dataset_audited.build.sqlite'
con=sqlite3.connect(tmp);con.execute('PRAGMA foreign_keys=ON')
con.execute('DROP VIEW IF EXISTS recommended_movies')
for t in ['row_audit','movie_sources','ratings_movielens','archive_candidates','movies']:con.execute('DROP TABLE IF EXISTS '+t)
def table(name,records,key=None,foreign=False):
 fields=list(records[0]);numeric={'year':'INTEGER','source_count':'INTEGER','runtime_minutes':'REAL','imdb_average_rating':'REAL','imdb_num_votes':'INTEGER','rating':'REAL','timestamp':'INTEGER'}
 defs=[]
 for c in fields:defs.append('"'+c+'" '+numeric.get(c,'TEXT')+(' PRIMARY KEY' if c==key else '')+(' REFERENCES movies(movie_id)' if foreign and c=='movie_id' else ''))
 con.execute('CREATE TABLE '+name+' ('+','.join(defs)+')')
 con.executemany('INSERT INTO '+name+' VALUES ('+','.join('?' for _ in fields)+')',[[None if r[f]=='' else r[f] for f in fields] for r in records])
 return len(records)
counts={}
counts['movies']=table('movies',read('master_movies_audited.csv'),'movie_id')
counts['row_audit']=table('row_audit',read('row_by_row_audit.csv'),'movie_id',True)
counts['movie_sources']=table('movie_sources',read('master_sources.csv'),foreign=True)
counts['ratings_movielens']=table('ratings_movielens',read('ratings_movielens_matched.csv'),foreign=True)
counts['archive_candidates']=table('archive_candidates',read('additional_mongolian_candidates.csv'),'candidate_id')
con.execute("CREATE VIEW recommended_movies AS SELECT * FROM movies WHERE description_screening_status='passes_basic_screen_not_semantically_verified'")
con.execute('CREATE INDEX idx_audited_group ON movies(catalog_group)');con.execute('CREATE INDEX idx_audited_imdb ON movies(imdb_id)')
con.commit();assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok';assert not con.execute('PRAGMA foreign_key_check').fetchall()
assert con.execute('SELECT COUNT(*) FROM recommended_movies').fetchone()[0]==len(read('recommendation_catalog.csv'))
con.close();tmp.replace(path)
print('Verified audited SQLite',json.dumps(counts))
