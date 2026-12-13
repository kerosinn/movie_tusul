from collect_dataset import get
import json
url='https://cms.kinosan.mn/api/movie/all/list?userId=null&page=1&genre=35&providerChannel=&contentRating=&erembe=new'
d=get(url);r=d.get('data',{}).get('list',[])
print('genre filtered rows',len(r),flush=True)
for x in r[:8]:
 detail=get('https://cms.kinosan.mn/api/movie/detail/'+str(x['id'])+'?userId=null')['data']
 print(x['movieName'],detail.get('movieGenres'),flush=True)
