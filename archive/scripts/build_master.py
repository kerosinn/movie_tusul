"""Deduplicate catalogue records with explicit evidence and unresolved review queues."""
import collections,csv,gzip,json,pathlib,re
from collect_dataset import OUT,save
from prepare_dataset import read,genres,norm
from match_imdb import titlekey
ROOT=pathlib.Path(__file__).resolve().parents[2]
GENRE_MAP={'Science Fiction':'Шинжлэх ухааны','Sci-Fi':'Шинжлэх ухааны','Mystery':'Нууцлаг',
 'Biography':'Намтар','Music':'Хөгжмийн','Musical':'Мюзикл','Sport':'Спортын','Western':'Өрнөдийн',
 'Children':'Хүүхдийн','Film-Noir':'Хар кино','War':'Дайнт'}
GENRE_MAP.update({'drama film':'Драм','comedy film':'Инээдмийн','action film':'Тулаант',
 'historical film':'Түүхэн','adventure film':'Адал явдалт','documentary film':'Баримтат',
 'romance film':'Романтик','horror film':'Аймшиг','war film':'Дайнт','thriller film':'Триллер'})
def gs(text):
    return genres('|'.join(GENRE_MAP.get(x,x) for x in re.split('[|,]',text) if x and x not in ['(no genres listed)','ХАДМАЛ','ДУУ ОРУУЛАЛТТАЙ']))
def minute(text):
    h=re.search(r'(\d+)\s*ц',text);m=re.search(r'(\d+)\s*м',text)
    return (int(h[1])*60 if h else 0)+(int(m[1]) if m else 0) or ''
def main():
    kin=read('kinosan_movies.csv');look=read('looktv_catalog.csv');membership=read('looktv_category_membership.csv')
    lookcats=collections.defaultdict(set)
    for m in membership:lookcats[m['looktv_id']].add(m['category'].strip())
    cats_foreign={'LOOKTV_BOX_HOLLYWOOD','LOOKTV_BOX_ASIAN','LOOKTV_HOME_CHINESE','LOOKTV_HOME_JAPANESE','LOOKTV_HOME_EUROPE'}
    cats_foreign.update(m['category'].strip() for m in membership if m['category_label'].strip() in ['Холливуд','Ази'])
    pool=[]
    def base(sid,title,year,group,basis,gg,ov,dr,cast,duration,age,poster,url):
        return {'source_id':sid,'title':title.strip(),'year':str(year),'catalog_group':group,'group_basis':basis,
          'genres':gs(gg),'overview':ov if ov and ov.strip() not in ['-','.','...'] else '',
          'director':dr,'cast':cast,'runtime_minutes':duration,'age_rating_raw':age,'poster_url':poster,'source_url':url}
    for k in kin:
        if k['content_type_raw']!='movie':continue
        pool.append(base(k['movie_id'],k['title'],k['year'],'mongolian','kinosan_catalog',k['genres'],k['overview'],k['director'],k['cast'],minute(k['duration_raw']),k['age_rating_raw'],k['poster_url'],k['source_url']))
    for l in look:
        if l['content_type']!='movie':continue
        cats=lookcats[l['looktv_id']]
        if l['mongolia_package']=='True' or l['mongolian_category']=='True':group,basis='mongolian','looktv_mongolian_catalog'
        elif cats&cats_foreign or set(l['package_ids'].split('|'))&{'SVOD_HOLLYWOOD','SVOD_RUSSIA','SVOD_ASIA'}:group,basis='foreign','looktv_foreign_category_or_package'
        else:group,basis='unknown','not_established'
        pool.append(base('looktv:'+l['looktv_id'],l['title'],l['year'],group,basis,l['genres'],l['overview'],l['director'],l['cast'],l['duration_minutes'],l['age_rating_raw'],l['poster_url'],l['source_url']))
    # Merge exact standardized title + release year only; keep all source identities.
    groups=collections.defaultdict(list)
    for x in pool:
        key=(titlekey(x['title']),x['year']) if x['year'] else (x['source_id'],'unknown')
        groups[key].append(x)
    imdbby=collections.defaultdict(dict)
    imdbid={}
    for x in read('imdb_title_candidates.csv'):
        imdbid[x['tconst']]=x
        for t in [x['primaryTitle'],x['originalTitle']]:imdbby[(titlekey(t),x['startYear'])][x['tconst']]=x
    imdb_rating={x['tconst']:x for x in read('imdb_ratings_subset.csv')}
    wdbytitle=collections.defaultdict(dict); wdentities=collections.defaultdict(list)
    if (OUT/'wikidata_mongolian_films.csv').exists():
        for x in read('wikidata_mongolian_films.csv'):wdentities[x['film']].append(x)
        for entity,ww in wdentities.items():
            for w in ww:
                for t in [w['filmLabel'],w.get('title','')]:
                    if t:wdbytitle[titlekey(t)][entity]=ww
    movies=[];sources=[];reviews=[];imdbmatches=[]
    for key,rr in groups.items():
        first=rr[0];out={'movie_id':first['source_id'],'title':first['title'],'year':first['year']}
        scope={r['catalog_group'] for r in rr if r['catalog_group']!='unknown'}
        out['catalog_group']=next(iter(scope)) if len(scope)==1 else 'unknown'
        out['classification_basis']='|'.join(sorted({r['group_basis'] for r in rr}))
        out['classification_status']='source_catalog_classification_not_production_country'
        out['production_countries']=''
        out['wikidata_id']='';out['wikidata_match_status']='unmatched'
        out['source_ids']='|'.join(r['source_id'] for r in rr)
        out['source_count']=len(rr)
        out['merge_method']='normalized_title_and_year' if len(rr)>1 else 'single_source'
        for f in ['genres','overview','director','cast','runtime_minutes','age_rating_raw','poster_url']:
            best=max(rr,key=lambda r:len(str(r[f])))
            out[f]=best[f];out[f+'_source']=best['source_id'] if best[f] else ''
        candidates=list(imdbby.get(key,{}).values())
        wd=[ww for ww in wdbytitle.get(key[0],{}).values()
            if not {w['date'][:4] for w in ww if w['date']} or key[1] in {w['date'][:4] for w in ww if w['date']}]
        if len(wd)==1:
            ww=wd[0];out['wikidata_id']=ww[0]['film'].rsplit('/',1)[-1]
            out['wikidata_match_status']='unique_title_year_candidate' if any(w['date'] for w in ww) else 'unique_title_candidate_year_missing_in_wikidata'
            out['production_countries']='|'.join(sorted({w['countryLabel'] for w in ww if w['countryLabel']}))
            out['catalog_group']='mongolian';out['classification_status']='wikidata_country_statement_title_match_candidate'
            if not out['director']:
                out['director']='|'.join(sorted({w['directorLabel'] for w in ww if w['directorLabel'] and not re.fullmatch(r'Q\d+',w['directorLabel'])}))
                out['director_source']='wikidata:'+out['wikidata_id'] if out['director'] else ''
            if not out['genres']:
                out['genres']=gs('|'.join(sorted({w['genreLabel'] for w in ww if w['genreLabel'] and not re.fullmatch(r'Q\d+',w['genreLabel'])})))
                out['genres_source']='wikidata:'+out['wikidata_id'] if out['genres'] else ''
            wdids={w['imdb'] for w in ww if w['imdb']}
            if len(wdids)==1:
                wd_id=next(iter(wdids));d=imdbid.get(wd_id)
                if d and d['startYear']==key[1]:candidates=[d]
        if len(candidates)==1 and out['runtime_minutes'] and candidates[0]['runtimeMinutes']:
            if abs(float(out['runtime_minutes'])-float(candidates[0]['runtimeMinutes']))>15:
                reviews.append({'movie_id':out['movie_id'],'reason':'imdb_runtime_conflict_gt15min','candidate_ids':candidates[0]['tconst']})
                candidates=[]
        out['imdb_id']='';out['imdb_match_status']='unmatched';out['imdb_average_rating']='';out['imdb_num_votes']=''
        if len(candidates)==1:
            d=candidates[0];out['imdb_id']=d['tconst'];out['imdb_match_status']='wikidata_id_and_year_candidate' if out['wikidata_id'] and d['tconst'] in {w['imdb'] for w in wd[0]} else 'unique_exact_title_year_candidate'
            rat=imdb_rating.get(d['tconst'],{})
            out['imdb_average_rating']=rat.get('averageRating','');out['imdb_num_votes']=rat.get('numVotes','')
            if not out['genres']:
                out['genres']=gs(d['genres']);out['genres_source']='imdb:'+d['tconst']
            if not out['runtime_minutes']:
                out['runtime_minutes']=d['runtimeMinutes'];out['runtime_minutes_source']='imdb:'+d['tconst']
            imdbmatches.append({'movie_id':out['movie_id'],'imdb_id':d['tconst'],'catalog_title':out['title'],'imdb_title':d['primaryTitle'],'year':out['year'],'status':out['imdb_match_status']})
        elif len(candidates)>1:
            out['imdb_match_status']='ambiguous'
            reviews.append({'movie_id':out['movie_id'],'reason':'multiple_imdb_titles_same_name_year','candidate_ids':'|'.join(d['tconst'] for d in candidates)})
        if len(scope)>1:reviews.append({'movie_id':out['movie_id'],'reason':'conflicting_origin_groups','candidate_ids':out['source_ids']})
        if len(rr)>1:
            runtimes=[float(r['runtime_minutes']) for r in rr if r['runtime_minutes']]
            if len(runtimes)>1 and max(runtimes)-min(runtimes)>15:reviews.append({'movie_id':out['movie_id'],'reason':'title_year_match_runtime_conflict_gt15min','candidate_ids':out['source_ids']})
        out['on_looktv']='listed_in_catalog' if any(r['source_id'].startswith('looktv:') for r in rr) else 'unknown'
        out['on_univision']='unknown';out['on_netflix']='unknown'
        out['text_similarity_ready']=len(out['overview'])>=20
        out['genre_filter_ready']=bool(out['genres'])
        out['feature_text']=' '.join(str(out[f]).replace('|',' ') for f in ['genres','overview','director','cast'])
        movies.append(out)
        for r in rr:sources.append({'movie_id':out['movie_id'],'source_id':r['source_id'],'title':r['title'],'year':r['year'],'source_url':r['source_url']})
        if out['wikidata_id']:sources.append({'movie_id':out['movie_id'],'source_id':'wikidata:'+out['wikidata_id'],'title':out['title'],'year':out['year'],'source_url':'https://www.wikidata.org/wiki/'+out['wikidata_id']})
        if out['imdb_id']:sources.append({'movie_id':out['movie_id'],'source_id':'imdb:'+out['imdb_id'],'title':out['title'],'year':out['year'],'source_url':'https://www.imdb.com/title/'+out['imdb_id']+'/'})
    movies.sort(key=lambda x:(x['catalog_group'],x['title'],x['year']))
    save('master_movies.csv',movies)
    for group in ['mongolian','foreign','unknown']:save('movies_'+group+'.csv',[x for x in movies if x['catalog_group']==group],list(movies[0]))
    save('master_sources.csv',sources)
    save('master_review_queue.csv',reviews,['movie_id','reason','candidate_ids'])
    save('imdb_matches.csv',imdbmatches,['movie_id','imdb_id','catalog_title','imdb_title','year','status'])
    # Join MovieLens interactions only by IMDb bridge plus an exact title/year candidate.
    links={r['movieId']:'tt'+r['imdbId'].zfill(7) for r in csv.DictReader((ROOT/'data/reference/movielens_links.csv').open(encoding='utf-8')) if r['imdbId']}
    imdb_to_master=collections.defaultdict(list)
    for x in movies:
        if x['imdb_id']:imdb_to_master[x['imdb_id']].append(x['movie_id'])
    ratings=[]
    for r in csv.DictReader((ROOT/'data/reference/movielens_ratings.csv').open(encoding='utf-8')):
        mm=imdb_to_master.get(links.get(r['movieId'],''),[])
        if len(mm)==1:ratings.append({'user_id':'movielens:'+r['userId'],'movie_id':mm[0],'rating':r['rating'],'timestamp':r['timestamp'],'source':'movielens_latest_small_2018','identity_link':'catalog_imdb_unique_title_year_candidate'})
    save('ratings_movielens_matched.csv',ratings,['user_id','movie_id','rating','timestamp','source','identity_link'])
    keys={x['movie_id'] for x in movies}
    assert len(keys)==len(movies)
    assert all(r['movie_id'] in keys for r in ratings)
    assert len({(r['user_id'],r['movie_id']) for r in ratings})==len(ratings)
    summary={'kinosan_index_rows':len(read('kinosan_index.csv')),'kinosan_detail_rows':len(kin),
        'kinosan_detail_missing_ids':sorted({r['kinosan_id'] for r in read('kinosan_index.csv')}-{r['kinosan_id'] for r in kin}),
        'looktv_all_catalog_rows':len(look),'looktv_movie_records':sum(x['content_type']=='movie' for x in look),
        'source_movie_rows':len(pool),'master_movie_records':len(movies),'merged_source_records':len(pool)-len(movies),
        'catalog_groups':dict(collections.Counter(x['catalog_group'] for x in movies)),
        'missing_fields':{f:sum(not x[f] for x in movies) for f in ['year','genres','overview','director','cast','runtime_minutes','poster_url']},
        'text_similarity_ready':sum(x['text_similarity_ready'] for x in movies),
        'imdb_unique_exact_title_year_candidates':len(imdbmatches),'imdb_with_aggregate_rating':sum(bool(x['imdb_average_rating']) for x in movies),
        'wikidata_matched_movie_candidates':sum(bool(x['wikidata_id']) for x in movies),
        'matched_movielens_ratings':len(ratings),'matched_movielens_users':len({x['user_id'] for x in ratings}),
        'matched_movielens_movies':len({x['movie_id'] for x in ratings}),'review_queue_rows':len(reviews),
        'wowkino_bulk_status':'HTTP 403; one supplied page kept as unverified metadata separately',
        'univision_status':'No direct catalogue obtained','netflix_status':'No current availability obtained',
        'completeness':'All discovered Kinosan IDs attempted; all received LookTV categories included. Source missing fields remain missing; identity candidates are not manual verification.'}
    (OUT/'master_quality.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':main()
