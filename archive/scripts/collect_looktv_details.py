"""Read each advertised movie's public metadata, excluding playback/user operations.
Two workers with a shared 0.4s request spacing; cached and resumable.
"""
import concurrent.futures,threading,time,json
from collect_dataset import get,OUT,save,RAW
from prepare_dataset import read
R=[r for r in read('looktv_catalog.csv') if r['content_type']=='movie']
assetmap={r['looktv_id']:r['looktv_asset_external_id'] for r in R if r.get('looktv_asset_external_id')}
if (OUT/'looktv_asset_mapping.csv').exists():
 assetmap.update({r['looktv_id']:r['asset_external_id'] for r in read('looktv_asset_mapping.csv')})
for path in RAW.glob('*.json'):
 try:
  obj=json.loads(path.read_text(encoding='utf-8'));response=obj.get('response')
  if isinstance(response,list):
   for x in response:
    if isinstance(x,dict) and x.get('responseElementType')=='Video' and x.get('assetExternalId'):assetmap[str(x['id'])]=x['assetExternalId']
 except (ValueError,KeyError):pass
lock=threading.Lock();last=[0.0]
def one(r):
 with lock:
  delay=.3-(time.monotonic()-last[0])
  if delay>0:time.sleep(delay)
  last[0]=time.monotonic()
 ext=assetmap.get(r['looktv_id'],r['looktv_external_id'].removesuffix('_S'))
 u='https://looktv.mn/RTEFacade/GetVideoAsset?client=json&external_id='+ext
 try:
  d=get(u).get('response',{})
  if d.get('status')=='FAILURE':raise ValueError(str(d))
  if d.get('responseElementType')!='VideoAsset':raise ValueError('Unexpected metadata schema')
  people=d.get('contributors',[])
  def names(role):return '|'.join((p.get('firstName','')+' '+p.get('lastName','')).strip() for p in people if p.get('role')==role)
  return {'looktv_id':r['looktv_id'],'external_id':ext,'title':d.get('name') or '', 'year':d.get('year') or '',
   'overview':d.get('description') or '', 'keywords':d.get('keywords') or '',
   'genres':'|'.join(g.get('name','') for g in d.get('genreEntityList',[])),
   'director':names('Director'),'cast':names('Actor'),'duration_minutes':round(d['duration']/60000,2) if d.get('duration') else '',
   'countries_raw':json.dumps(d.get('countries',[]),ensure_ascii=False),'source_url':u,'error':''}
 except Exception as e:
  return {'looktv_id':r['looktv_id'],'external_id':ext,'title':'','year':'','overview':'','keywords':'','genres':'','director':'','cast':'','duration_minutes':'','countries_raw':'','source_url':u,'error':str(e)}
rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 for i,r in enumerate(pool.map(one,R),1):
  rows.append(r)
  if i%100==0:
   save('looktv_movie_details.csv',rows)
   print('LookTV row detail verification',i,'/',len(R),'errors',sum(bool(x['error']) for x in rows),flush=True)
save('looktv_movie_details.csv',rows)
(OUT/'audit/looktv_detail_status.json').write_text(json.dumps({'requested':len(R),'received':len(rows),'errors':[r for r in rows if r['error']]},ensure_ascii=False,indent=2),encoding='utf-8')
print('LookTV details complete',len(rows),'errors',sum(bool(x['error']) for x in rows),flush=True)
