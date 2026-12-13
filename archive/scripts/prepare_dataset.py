"""Build conservative joins and a reproducible data quality receipt from snapshots."""
import collections,csv,datetime,json,pathlib,re,unicodedata
from collect_dataset import OUT,save

def read(name):
    with (OUT/name).open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def norm(s): return re.sub(r'[^\w]+','',unicodedata.normalize('NFC',s).casefold())
def present(s): return bool(s and s.strip())

GENRES={'Comedy':'Инээдмийн','Комеди':'Инээдмийн','Комедиa':'Инээдмийн','Комеди':'Инээдмийн','Romance':'Романтик',
 'Drama':'Драм','Драма':'Драм','Дурлалт':'Романтик','Action':'Тулаант','Adventure':'Адал явдалт',
 'Thriller':'Триллер','Horror':'Аймшиг','Crime':'Гэмт хэрэгт','Family':'Гэр бүлийн','History':'Түүхэн',
 'Documentary':'Баримтат','Animation':'Хүүхэлдэйн','Fantasy':'Зөгнөлт','Sci-Fi':'Шинжлэх ухааны','War':'Дайнт'}
def genres(s): return '|'.join(sorted(set(GENRES.get(x.strip(),x.strip()) for x in s.split('|') if x.strip())))

def main():
    kin=read('kinosan_movies.csv'); look=read('looktv_catalog.csv'); index=read('kinosan_index.csv')
    bykey=collections.defaultdict(list); bytitle=collections.defaultdict(list)
    for l in look:
        if l['content_type']!='movie': continue
        bykey[(norm(l['title']),l['year'])].append(l)
        bytitle[norm(l['title'])].append(l)
    merged=[]; matches=[]; review=[]; movie_sources=[]; matched_look=set()
    for k in kin:
        if k['content_type_raw']!='movie': continue
        row=dict(k); row['genres']=genres(row['genres']); row['looktv_ids']=''
        row['genre_source']='kinosan' if row['genres'] else ''
        row['overview_source']='kinosan' if row['overview'] else ''
        ls=bykey.get((norm(k['title']),k['year']),[]) if k['year'] else []
        if ls:
            row['on_looktv']='listed_in_public_catalog'
            row['looktv_ids']='|'.join(l['looktv_id'] for l in ls)
            for l in ls:
                matched_look.add(l['looktv_id'])
                matches.append({'movie_id':k['movie_id'],'looktv_id':l['looktv_id'],'kinosan_title':k['title'],'looktv_title':l['title'],'year':k['year'],'method':'normalized_title_and_year_exact','review_status':'candidate_exact_not_manually_reviewed'})
                movie_sources.append({'movie_id':k['movie_id'],'source':'looktv','source_id':l['looktv_id'],'source_url':l['source_url'],'retrieved_at':l['retrieved_at']})
            best=max(ls,key=lambda x:len(x['overview']))
            if not row['genres']:
                row['genres']=genres(best['genres']); row['genre_source']='looktv_exact_title_year_candidate'
            if not row['overview']:
                row['overview']=best['overview']; row['overview_source']='looktv_exact_title_year_candidate'
            if len(ls)>1:
                review.append({'movie_id':k['movie_id'],'title':k['title'],'year':k['year'],'looktv_ids':row['looktv_ids'],'reason':'multiple_looktv_catalog_entries_same_title_year'})
        elif norm(k['title']) in bytitle:
            review.append({'movie_id':k['movie_id'],'title':k['title'],'year':k['year'],'looktv_ids':'|'.join(l['looktv_id'] for l in bytitle[norm(k['title'])]),'reason':'same_title_but_year_conflict_or_missing'})
        movie_sources.append({'movie_id':k['movie_id'],'source':'kinosan','source_id':k['kinosan_id'],'source_url':k['source_url'],'retrieved_at':k['retrieved_at']})
        row['feature_text']=' '.join([row['genres'].replace('|',' '),row['overview'],row['director'].replace('|',' '),row['cast'].replace('|',' ')])
        row['recommendation_ready']='true' if row['year'] and row['genres'] and row['overview'] else 'false'
        row['text_similarity_ready']='true' if len(row['overview'])>=20 else 'false'
        merged.append(row)
    save('movies.csv',merged)
    save('genre_annotation_queue.csv',[{'movie_id':x['movie_id'],'title':x['title'],'year':x['year'],
        'overview':x['overview'],'genres_to_fill':'','annotation_source_url':'','annotation_status':'pending'}
        for x in merged if not x['genres']],['movie_id','title','year','overview','genres_to_fill','annotation_source_url','annotation_status'])
    save('source_matches.csv',matches,['movie_id','looktv_id','kinosan_title','looktv_title','year','method','review_status'])
    save('matching_review.csv',review,['movie_id','title','year','looktv_ids','reason'])
    save('movie_sources.csv',movie_sources)
    mongolian=[l for l in look if (l['mongolia_package']=='True' or l.get('mongolian_category')=='True') and l['content_type']=='movie']
    save('looktv_mongolian_catalog.csv',mongolian,list(look[0]))
    candidates=[l for l in mongolian if l['looktv_id'] not in matched_look]
    save('looktv_mongolia_package_unmatched.csv',candidates,list(look[0]))
    # Empty contract only: never fabricate user interactions.
    if not (OUT/'ratings.csv').exists(): save('ratings.csv',[],['user_id','movie_id','rating','rated_at'])
    metrics={'index_records':len(index),'kinosan_details':len(kin),'looktv_catalog_entries':len(look),
      'looktv_movies':sum(l['content_type']=='movie' for l in look),'looktv_series':sum(l['content_type']=='series' for l in look),
      'final_movie_rows':len(merged),'exact_candidate_matched_movies':sum(bool(x['looktv_ids']) for x in merged),
      'ready_with_year_genre_overview':sum(x['recommendation_ready']=='true' for x in merged),
      'ready_for_overview_text_similarity':sum(x['text_similarity_ready']=='true' for x in merged),
      'looktv_mongolian_category_or_package_movies':len(mongolian),
      'unmatched_mongolia_package_movies':len(candidates),'manual_review_rows':len(review),
      'missing_by_field':{f:sum(not present(x.get(f,'')) for x in merged) for f in ['title','year','genres','overview','director','cast','poster_url']},
      'duplicate_movie_ids':len(merged)-len({x['movie_id'] for x in merged}),
      'duplicate_normalized_title_year_groups':[{'title_key':k[0],'year':k[1],'count':v} for k,v in collections.Counter((norm(x['title']),x['year']) for x in merged).items() if v>1],
      'year_min':min([int(x['year']) for x in merged if x['year']],default=None),'year_max':max([int(x['year']) for x in merged if x['year']],default=None),
      'real_user_ratings':len(read('ratings.csv')),
      'limitations':(['Partial detail enrichment; index is wider than movies.csv.'] if len(kin)<len(index) else [])+['Exact title/year matches are candidates, not manual identity verification.', 'LookTV package membership is not independent proof of production country.', 'Univision contentProvider label in LookTV is not proof of current Univision availability.', 'Unlisted platform availability remains unknown.', 'No open redistribution license confirmed.', 'Catalogue availability is an observation, not playback entitlement.', 'Kinosan aggregate zero ratings retained raw; do not interpret as a user dislike.']}
    assert metrics['duplicate_movie_ids']==0
    assert all(x['on_univision']=='unknown' for x in merged)
    assert all(not r['movie_id'] or r['movie_id'] in {x['movie_id'] for x in merged} for r in read('ratings.csv'))
    (OUT/'quality.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(metrics,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
