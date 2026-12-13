from collect_dataset import get
import json,collections
for cat in ['LOOKTV_TVOD','LOOKTV_HOME_FILTER_COMEDY','LOOKTV_HOME_FILTER_ADAC']:
 u='https://looktv.mn/RTEFacade/GetUnifiedList?client=json&statuses=published&filter_empty_categories=true&external_category_id='+cat
 d=get(u); r=d.get('response',[])
 print(cat,d.get('metadata'))
 if isinstance(r,list):
  print(collections.Counter(x.get('responseElementType') for x in r))
  print(json.dumps(r[:1],ensure_ascii=False)[:2500])
 else: print(r)
