"""Collect public catalogue metadata only; never fetch playback or user endpoints.

python collect_dataset.py --max-details 500
Cached responses make reruns resumable. This snapshot is NOT an open-licensed dataset.
"""
import argparse, csv, datetime, hashlib, json, pathlib, re, time, urllib.request, urllib.error, urllib.parse

ROOT=pathlib.Path(__file__).resolve().parents[2]
RAW=ROOT/'data'/'catalog_cache'; RAW.mkdir(parents=True,exist_ok=True)
OUT=ROOT/'data'/'processed'; OUT.mkdir(parents=True,exist_ok=True)
LOG=ROOT/'data'/'requests.jsonl'
NOW=datetime.datetime.now(datetime.timezone.utc).isoformat()

def get(url):
    path=RAW/(hashlib.sha256(url.encode()).hexdigest()+'.json')
    if path.exists(): return json.loads(path.read_text(encoding='utf-8'))
    time.sleep(.25)
    for attempt in range(3):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'MongolianMovieResearch/0.1 (academic catalogue metadata)'})
            with urllib.request.urlopen(req,timeout=25) as r: d=json.load(r)
            path.write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8')
            with LOG.open('a',encoding='utf-8') as f: f.write(json.dumps({'url':url,'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'cache':str(path.relative_to(ROOT))},ensure_ascii=False)+'\n')
            return d
        except urllib.error.HTTPError as e:
            if e.code in (401,403,404): raise
            if attempt==2: raise
            time.sleep(2+attempt*2)
        except Exception:
            if attempt==2: raise
            time.sleep(2+attempt*2)

def save(name,rows,fields=None):
    if not rows and not fields: return
    fields=fields or list(rows[0])
    with (OUT/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)

def flat(v):
    return re.sub(r'\s+',' ',re.sub('<[^>]*>',' ',v or '')).strip()

def kin_collect(limit):
    index={}; pages=0; complete=False
    for page in range(1,101):
        url=f'https://cms.kinosan.mn/api/movie/all/list?userId=null&page={page}&genre=&providerChannel=&contentRating=&erembe=new'
        data=get(url)
        items=data.get('data',{}).get('list',[])
        new=[x for x in items if str(x['id']) not in index]
        if not items: complete=True; break
        if not new: break
        for x in new: index[str(x['id'])]=x
        pages=page
        if page%10==0: print(f'Kinosan index: {page} pages, {len(index)} records',flush=True)
    save('kinosan_index.csv',[{'kinosan_id':k,'title':x.get('movieName'),'aggregate_rating_raw':x.get('kinosanRate'),'source_url':f'https://www.kinosan.mn/movie/{k}'} for k,x in index.items()])
    rows=[]; providers=[]; errors=[]
    for i,(mid,x) in enumerate(list(index.items())[:limit],1):
        try:
            u=f'https://cms.kinosan.mn/api/movie/detail/{mid}?userId=null'
            d=get(u).get('data')
            if not isinstance(d,dict) or not d.get('movieName'): raise ValueError('Missing movie data')
            credits=d.get('movieActors') or []
            genres=d.get('movieGenres') or []
            yr=re.search(r'\b(?:19|20)\d{2}\b',str(d.get('createYear','')))
            names=[g.get('title') or g.get('genreName') or g.get('name') or '' for g in genres if isinstance(g,dict)]
            row={'movie_id':'kinosan:'+mid,'kinosan_id':mid,'title':flat(d.get('movieName')),'year':int(yr.group()) if yr else '',
                 'content_type_raw':d.get('type',''),'genres':'|'.join(names),'overview':flat(d.get('movieDescription')),
                 'director':'|'.join(c.get('actorName','') for c in credits if c.get('moviePosition')=='Найруулагч'),
                 'cast':'|'.join(c.get('actorName','') for c in credits if c.get('moviePosition')=='Жүжигчин'),
                 'duration_raw':d.get('duration') or '', 'age_rating_raw':d.get('contentRating') or '',
                 'kinosan_rating_raw':d.get('kinosanRate'),'poster_url':d.get('movieImage') or '',
                 'source_url':f'https://www.kinosan.mn/movie/{mid}','retrieved_at':NOW,
                 'reuse_license':'not_confirmed','on_looktv':'unknown','on_univision':'unknown'}
            rows.append(row)
            pu=f'https://cms.kinosan.mn/api/movie/where-to-watch/{mid}'
            pd=get(pu).get('data') or []
            for p in pd:
                providers.append({'movie_id':row['movie_id'],'provider':p.get('providerChannelTitle'),
                    'provider_url':p.get('providerChannelRedirectUrl'),'evidence_source':'kinosan','evidence_url':pu,
                    'availability_status':'listed_by_kinosan_not_directly_verified','retrieved_at':NOW})
        except Exception as e:
            errors.append({'source':'kinosan','id':mid,'error':str(e)})
        if i%25==0:
            save('kinosan_movies.csv',rows); save('platform_evidence.csv',providers)
            print(f'Kinosan details: {i}/{min(limit,len(index))}, successful {len(rows)}',flush=True)
    save('kinosan_movies.csv',rows); save('platform_evidence.csv',providers)
    return rows,providers,errors,{'index_records':len(index),'pages':pages,'index_ended_on_empty_page':complete,'details_limit':limit}

def look_collect():
    filters=get('https://looktv.mn/RTEFacade/GetUnifiedList?client=json&statuses=published&filter_empty_categories=true&external_category_id=HOME_CATEGORY_FILTERS')
    categories=[(x['externalId'],x['name']) for x in filters['response']]
    categories.extend([('LOOKTV_HOME_NOMADIA','Nomadia Originals'),('LOOKTV_HOME_RECENTLYADDED','Recently added'),
        ('LOOKTV_BOX_MONGOLIAN','BOX Монгол'),('LOOKTV_BOX_MONGOLHD','Монгол HD төслийн кинонууд'),('LOOKTV_BOX_NOMADIA','Nomadia Pictures - Онцлох кино')])
    # Discover advertised rental catalogue categories; never guess hidden endpoints.
    root=get('https://looktv.mn/RTEFacade/GetUnifiedList?client=json&statuses=published&filter_empty_categories=true&external_category_id=LOOKTV_TVOD')
    categories.extend((x['externalId'],x['name']) for x in root.get('response',[]) if x.get('externalId'))
    categories=list(dict.fromkeys(categories))
    items={}; memberships=[]; errors=[]; totals=[]
    for cat,label in categories:
        cat=cat.strip()
        url='https://looktv.mn/RTEFacade/GetUnifiedList?client=json&external_category_id='+urllib.parse.quote(cat)
        try:
            d=get(url); response=d.get('response',[])
            if not isinstance(response,list): raise ValueError(str(response)[:150])
            totals.append({'category':cat,'label':label,'reported_total':d.get('metadata',{}).get('fullLength'),'received':len(response)})
            for child in response:
                if child.get('responseElementType')=='Page' and child.get('externalId'):
                    pair=(child['externalId'],child.get('name',''))
                    if pair not in categories and len(categories)<100: categories.append(pair)
            for x in response:
                if x.get('responseElementType') not in ['Video','TvShowSeriesPage']: continue
                key=str(x.get('id')); items[key]=x
                memberships.append({'looktv_id':key,'category':cat,'category_label':label,'source_url':url})
            print(f'LookTV {label}: {len(response)} records',flush=True)
        except Exception as e: errors.append({'source':'looktv','id':cat,'error':str(e)})
    rows=[]
    for key,x in items.items():
        d=x.get('tvShowSeries') or x
        series=bool(x.get('tvShowSeries'))
        gs=d.get('genres') if series else x.get('genreEntityList')
        gs=gs or []
        people=d.get('contributors') or []
        ex={z['name']:z.get('value') for z in (x.get('extrafields') or [])}
        groups=[g.get('externalId','') for g in x.get('securityGroups',[])]
        countries=d.get('countries') or []
        images=d.get('attachments') or []
        poster=next((a.get('value','') for a in images if a.get('name','').lower()=='verticalimage'),'')
        rows.append({'looktv_id':key,'looktv_external_id':x.get('externalId',''),'looktv_asset_external_id':x.get('assetExternalId',''),'title':flat(d.get('name') or x.get('name')),
            'year':d.get('year') or '', 'content_type':'series' if series else x.get('type','unknown').lower(),
            'genres':'|'.join(g.get('name','') for g in gs if isinstance(g,dict)),
            'overview':flat(d.get('description')),'director':'|'.join(flat(c.get('firstName','')+' '+c.get('lastName','')) for c in people if c.get('role')=='Director'),
            'cast':'|'.join(flat(c.get('firstName','')+' '+c.get('lastName','')) for c in people if c.get('role')=='Actor'),
            'duration_minutes':round(d['duration']/60000,2) if isinstance(d.get('duration'),(int,float)) else '',
            'age_rating_raw':d.get('prName') or '', 'countries_raw':json.dumps(countries,ensure_ascii=False),
            'mongolia_package':'SVOD_MONGOLIA' in groups,
            'mongolian_category':any(m['category'] in ['LOOKTV_BOX_MONGOLIAN','LOOKTV_BOX_MONGOLHD'] for m in memberships if m['looktv_id']==key),
            'package_ids':'|'.join(groups),
            'imdb_rating_reported_by_looktv':ex.get('IMDB',''),'poster_url':'https://looktv.mn/RTEFacade/images'+poster if poster.startswith('/') else poster,
            'source_url':next(m['source_url'] for m in memberships if m['looktv_id']==key),
            'retrieved_at':NOW,'reuse_license':'not_confirmed'})
    save('looktv_catalog.csv',rows); save('looktv_category_membership.csv',memberships)
    (OUT/'looktv_category_coverage.json').write_text(json.dumps(totals,ensure_ascii=False,indent=2),encoding='utf-8')
    return rows,errors

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--max-details',type=int,default=500); a=parser.parse_args()
    look,le=look_collect()
    kin,pe,ke,meta=kin_collect(a.max_details)
    (OUT/'collection_summary.json').write_text(json.dumps({'retrieved_at':NOW,'kinosan':meta,'kinosan_detail_rows':len(kin),'looktv_catalog_rows':len(look),'errors':le+ke,'univision_direct':'unavailable: public movie-san returns app shell; no catalogue obtained','license':'No open reuse license confirmed. Local research snapshot only; publication rights require confirmation.'},ensure_ascii=False,indent=2),encoding='utf-8')
    print('Collection complete',flush=True)
