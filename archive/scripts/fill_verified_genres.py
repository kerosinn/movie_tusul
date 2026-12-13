"""Fill explicit published genre statements only; retain original raw metadata."""
import datetime,json
from collect_dataset import save,OUT
from prepare_dataset import read
evidence=[
 ('looktv:97569','Триллер','https://sede.mcu.gob.es/CatalogoICAA/es-es/Peliculas/Detalle?Pelicula=7197','Thriller'),
 ('kinosan:280','Аймшгийн','https://www.sonin.mn/news/peconomy/11652','03:30 сэтгэ-хүйн аймшгийн кино'),
 ('kinosan:2085','Инээдмийн','https://ubinfo.mn/uploads/c89c33ec-7cba-4aae-96a5-f1ec0c994fba.pdf','100 жилийн эморол инээдмийн уран сайхны кино'),
]
movies=read('master_movies_audited.csv');byid={r['movie_id']:r for r in movies};changes=[];sources=read('master_sources.csv')
for mid,genre,url,statement in evidence:
 r=byid[mid]
 if r['genres_combined']:continue
 r['genres_combined']=genre;r['genres_source']=url;r['genre_filter_ready']='true'
 r['feature_text_audited']=' '.join(r.get(f,'').replace('|',' ') for f in ['genres_combined','overview_best_available','director','cast','looktv_keywords']).strip()
 changes.append({'movie_id':mid,'title':r['title'],'field':'genres_combined','old_value':'','new_value':genre,'source_url':url,'source_genre_statement':statement,'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 if not any(s['movie_id']==mid and s['source_url']==url for s in sources):sources.append({'movie_id':mid,'source_id':'genre_research:'+mid,'title':r['title'],'year':r['year'],'source_url':url})
save('master_movies_audited.csv',movies);save('master_sources.csv',sources)
save('verified_genre_fill_changes.csv',changes,['movie_id','title','field','old_value','new_value','source_url','source_genre_statement','retrieved_at'])
for name,status in [('recommendation_catalog.csv','passes_basic_screen_not_semantically_verified'),('description_review_queue.csv','review'),('age21_classification_only.csv','metadata_only_no_plot_required_user_21plus')]:save(name,[r for r in movies if r['description_screening_status']==status],list(movies[0]))
print(json.dumps({'genres_filled':len(changes),'remaining_missing_genres':sum(not r['genres_combined'] for r in movies),'plots_generated':0}))
