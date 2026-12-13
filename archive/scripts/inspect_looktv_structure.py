from inspect_sources import fetch,RAW
import json
for cat in ['LOOKTV_HOME_FILTER_NOMORE_COMEDY','LOOKTV_HOME_ZURA']:
 s=fetch('https://looktv.mn/RTEFacade/GetUnifiedList?client=json&external_category_id='+cat,'looktv_'+cat+'.json')
 d=json.loads(s); print('TOTAL',d.get('metadata')); print(json.dumps(d.get('response',[])[:2],ensure_ascii=False)[:7000])
d=json.loads((RAW/'kinosan_page_1.json').read_text())['data']
print('KINOSAN META', {k:v for k,v in d.items() if k!='list'},'page rows',len(d['list']))
