"""Export validated catalogue and source tables to SQLite plus filtered training CSV."""
import csv,json,pathlib,sqlite3
from collect_dataset import OUT,save
from prepare_dataset import read
movies=read('master_movies.csv');sources=read('master_sources.csv');ratings=read('ratings_movielens_matched.csv')
reviews=read('master_review_queue.csv'); flagged={r['movie_id'] for r in reviews}
training=[m for m in movies if m['text_similarity_ready']=='True' and m['movie_id'] not in flagged]
save('training_catalog.csv',training,list(movies[0]))
p=OUT/'movie_dataset.sqlite';temp=OUT/'movie_dataset.build.sqlite'
con=sqlite3.connect(temp)
con.execute('PRAGMA foreign_keys=ON')
for t in ['movie_genres','movie_sources','ratings_movielens','movies']:con.execute('DROP TABLE IF EXISTS '+t)
numeric={'year':'INTEGER','runtime_minutes':'REAL','source_count':'INTEGER','imdb_average_rating':'REAL','imdb_num_votes':'INTEGER'}
columns=list(movies[0])
con.execute('CREATE TABLE movies ('+', '.join('"'+c+'" '+numeric.get(c,'TEXT')+(' PRIMARY KEY' if c=='movie_id' else '') for c in columns)+')')
con.executemany('INSERT INTO movies VALUES ('+','.join('?' for _ in columns)+')',[[None if m[c]=='' else m[c] for c in columns] for m in movies])
con.execute('CREATE TABLE movie_sources (movie_id TEXT REFERENCES movies(movie_id),source_id TEXT,title TEXT,year TEXT,source_url TEXT)')
con.executemany('INSERT INTO movie_sources VALUES (?,?,?,?,?)',[[r[c] for c in ['movie_id','source_id','title','year','source_url']] for r in sources])
con.execute('CREATE TABLE ratings_movielens (user_id TEXT,movie_id TEXT REFERENCES movies(movie_id),rating REAL CHECK(rating>=0.5 AND rating<=5),timestamp INTEGER,source TEXT,identity_link TEXT,PRIMARY KEY(user_id,movie_id))')
con.executemany('INSERT INTO ratings_movielens VALUES (?,?,?,?,?,?)',[[r[c] for c in ['user_id','movie_id','rating','timestamp','source','identity_link']] for r in ratings])
con.execute('CREATE TABLE movie_genres (movie_id TEXT REFERENCES movies(movie_id),genre TEXT,PRIMARY KEY(movie_id,genre))')
con.executemany('INSERT INTO movie_genres VALUES (?,?)',[(r['movie_id'],g) for r in movies for g in set(r['genres'].split('|')) if g])
con.execute('CREATE INDEX IF NOT EXISTS idx_movies_group ON movies(catalog_group)')
con.execute('CREATE INDEX IF NOT EXISTS idx_movies_imdb ON movies(imdb_id)')
con.execute('CREATE INDEX IF NOT EXISTS idx_ratings_movie ON ratings_movielens(movie_id)')
con.commit()
assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
assert not con.execute('PRAGMA foreign_key_check').fetchall()
assert con.execute('SELECT COUNT(*) FROM movies').fetchone()[0]==len(movies)
assert con.execute('SELECT COUNT(*) FROM ratings_movielens').fetchone()[0]==len(ratings)
con.close();temp.replace(p)
print('SQLite verified:',len(movies),'movies,',len(ratings),'ratings; training catalogue:',len(training))
