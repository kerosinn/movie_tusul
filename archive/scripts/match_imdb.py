"""Stream official IMDb basics; retain only title candidates for collected catalogues."""
import csv,gzip,json,pathlib,re,time,collections,unicodedata
from collect_dataset import OUT,save
from prepare_dataset import read,norm
ROOT=pathlib.Path(__file__).resolve().parents[2]
def titlekey(t):
    t=re.sub(r'\s*\((?:19|20)\d{2}\)\s*$','',t).strip()
    t=re.sub(r'^(.*), (The|A|An)$',lambda m:m[2]+' '+m[1],t)
    return norm(t)
def main():
    targets={titlekey(x['title']) for x in read('kinosan_index.csv')+read('looktv_catalog.csv')}
    targets.add(titlekey('Sense and Sensibility'))
    wdfile=OUT/'wikidata_mongolian_films.csv'
    wd=read(wdfile.name) if wdfile.exists() else []
    wdids={x['imdb'] for x in wd if x['imdb']}
    targets.update(titlekey(x.get(k,'')) for x in wd for k in ['filmLabel','title'] if x.get(k))
    subset=[];seen=0
    with gzip.open(ROOT/'data/reference/title.basics.tsv.gz','rt',encoding='utf-8') as f:
        h=f.readline().rstrip('\n').split('\t');idx={k:i for i,k in enumerate(h)}
        for line in f:
            v=line.rstrip('\n').split('\t');seen+=1
            if v[idx['titleType']] not in ('movie','tvMovie','video'):continue
            if v[idx['titleType']]=='video' and v[idx['runtimeMinutes']]!='\\N' and int(v[idx['runtimeMinutes']])<40:continue
            if v[0] not in wdids and titlekey(v[idx['primaryTitle']]) not in targets and titlekey(v[idx['originalTitle']]) not in targets:continue
            subset.append({k:('' if v[i]=='\\N' else v[i]) for k,i in idx.items()})
    save('imdb_title_candidates.csv',subset,h)
    ids={x['tconst'] for x in subset}; ratings=[]
    with gzip.open(ROOT/'data/reference/title.ratings.tsv.gz','rt',encoding='utf-8') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            if r['tconst'] in ids:ratings.append(r)
    save('imdb_ratings_subset.csv',ratings,['tconst','averageRating','numVotes'])
    print(json.dumps({'imdb_titles_scanned':seen,'title_candidates':len(subset),'rating_rows':len(ratings)}),flush=True)
if __name__=='__main__':main()
