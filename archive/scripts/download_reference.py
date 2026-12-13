"""Download official MovieLens and IMDb reference files, preserving their licenses."""
import urllib.request,pathlib,zipfile,json,datetime,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[2]
REF=ROOT/'data'/'reference';REF.mkdir(parents=True,exist_ok=True)
urls=[('https://files.grouplens.org/datasets/movielens/ml-latest-small.zip','ml-latest-small.zip'),
      ('https://datasets.imdbws.com/title.ratings.tsv.gz','title.ratings.tsv.gz'),
      ('https://datasets.imdbws.com/title.basics.tsv.gz','title.basics.tsv.gz')]
manifest=[]
for url,name in urls:
 p=REF/name
 if not p.exists():
  part=p.with_suffix(p.suffix+'.part')
  subprocess.run(['curl.exe','-L','--fail','--max-time','180','--output',str(part),url],check=True)
  part.replace(p)
  print('Downloaded',name,p.stat().st_size,flush=True)
 if name.endswith('.zip'):
  with zipfile.ZipFile(p) as z:
   # Extract only known files; do not trust archive paths.
   for n in ['README.txt','movies.csv','ratings.csv','links.csv','tags.csv']:
    (REF/('movielens_'+n)).write_bytes(z.read('ml-latest-small/'+n))
 manifest.append({'url':url,'file':name,'bytes':p.stat().st_size,'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat()})
(REF/'downloads.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
