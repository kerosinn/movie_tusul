"""Preserve human supplied labels separately from independently verified sources."""
from collect_dataset import save,OUT
from prepare_dataset import read
import json
labels={
'kinosan:2064':('Инээдмийн',''),
'kinosan:2679':('Романтик|Инээдмийн',''),
'kinosan:1493':('','Богино хэмжээний уран сайхны кино'),
'kinosan:1624':('Романтик|Драм',''),
'kinosan:2539':('Артхаус|Драм',''),
'kinosan:258':('Инээдмийн',''),
'kinosan:943':('Романтик|Уянгын',''),
'kinosan:2057':('Түүхэн|Драм',''),
'kinosan:1275':('Романтик|Инээдмийн','')}
r=read('master_movies_audited.csv');annotations=[]
for m in r:
 if m['movie_id'] not in labels:continue
 genre,form=labels[m['movie_id']]
 annotations.append({'movie_id':m['movie_id'],'title':m['title'],'genres_user':genre,'content_form_user':form,'provenance':'user_chat_2026-11-06','independently_verified':'false'})
 if genre:
  assert not m['genres_combined'] or m['genres_combined']==genre,(m['movie_id'],m['genres_combined'])
  m['genres_combined']=genre;m['genres_source']='user_chat_2026-11-06';m['genre_filter_ready']='true'
  m['feature_text_audited']=' '.join(m.get(f,'').replace('|',' ') for f in ['genres_combined','overview_best_available','director','cast','looktv_keywords']).strip()
 # Form is not automatically promoted to genre.
save('user_genre_annotations.csv',annotations)
save('master_movies_audited.csv',r)
for name,status in [('recommendation_catalog.csv','passes_basic_screen_not_semantically_verified'),('description_review_queue.csv','review'),('age21_classification_only.csv','metadata_only_no_plot_required_user_21plus')]:save(name,[m for m in r if m['description_screening_status']==status],list(r[0]))
note={'movie_id':'kinosan:2122','title':'1990','source':'user_chat_2026-11-06','supplied_links':['https://www.instagram.com/p/B6xyPgtBCDY/','https://www.facebook.com/ddishofficial/videos/1990-уран-сайхны-кино-бүтсэн-түүх/1818605964953847/'],'user_summary':'1990 оны ардчилсан хувьсгал ба нийгмийн шилжилтийн үед амьдарч байсан гурван найзын амьдрал, тэмцэл; 2020-01-24 нээлт; LVA Entertainment.','status':'User supplied information, not independently verified; not inserted into published synopsis or genre.'}
(OUT/'user_1990_information.json').write_text(json.dumps(note,ensure_ascii=False,indent=2),encoding='utf-8')
print('Genre fills',sum(bool(g) for g,f in labels.values()),'missing',sum(not m['genres_combined'] for m in r))
pending=[m for m in r if not m['genres_combined'] and m['catalog_group']=='mongolian' and m['movie_id'] not in {'kinosan:1493','kinosan:2122'}]
for i,m in enumerate(pending[:10],11):print(i,m['movie_id'],m['title'],m['year'])
