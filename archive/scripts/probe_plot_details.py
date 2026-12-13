from collect_dataset import get,OUT
from prepare_dataset import read
import json
look={x['title']:x for x in read('looktv_catalog.csv')}
for title in ['The Accused','Cursed','Adventureland']:
 x=look[title];external=x['looktv_external_id'].removesuffix('_S')
 u='https://looktv.mn/RTEFacade/GetVideoAsset?client=json&external_id='+external
 try:
  d=get(u);print(title,json.dumps(d,ensure_ascii=False)[:12000],flush=True)
 except Exception as e:print(title,str(e),flush=True)
