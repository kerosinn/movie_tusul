"""Compare official Mongol Kino archive categories without mixing dubbed films/newsreels."""
import pathlib,re,html,json,collections,urllib.request
from collect_dataset import OUT,save
from prepare_dataset import read
from match_imdb import titlekey
P=pathlib.Path('data/raw/new_sources')
P.mkdir(parents=True,exist_ok=True)
if not (P/'mongolkino_art.html').exists():
 with urllib.request.urlopen('https://mongol-kino.mn/art',timeout=30) as response:
  (P/'mongolkino_art.html').write_text(response.read().decode('utf-8'),encoding='utf-8')
s=(P/'mongolkino_art.html').read_text(encoding='utf-8')
rows=[]
for row in re.findall(r'<tr[^>]*class=["\x27][^"\x27]*catlist[^"\x27]*["\x27][^>]*>(.*?)</tr>',s,re.S):
 td=re.findall(r'<td[^>]*>(.*?)</td>',row,re.S)
 if len(td)<5:continue
 def clean(x):return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',x))).strip()
 title,category,year,director=map(clean,td[:4]);url=re.search(r'href=["\x27]([^"\x27]+)',td[4])
 y=re.search(r'(?:18|19|20)\d{2}',year)
 rows.append({'archive_title':title,'category':category,'year':y[0] if y else '',
  'director':director,'source_url':url[1] if url else ''})
save('mongolkino_archive_index.csv',rows)
master=read('master_movies.csv');bytitle=collections.defaultdict(list)
for m in master:bytitle[titlekey(m['title'])].append(m)
comparison=[]
for r in rows:
 if 'Уран сайхны кино' not in r['category']:continue
 title=re.sub(r'\s*уран сайхны киноны тайлбар.*$','',r['archive_title'],flags=re.I)
 title=re.sub(r'/[^/]+/','',title)
 title=re.split(r'\.\s*Монгол кино үйлдвэр',title,flags=re.I)[0]
 title=re.sub(r'\s*монгол кино\s*$','',title,flags=re.I)
 title=title.strip(' .,–-/')
 mm=bytitle.get(titlekey(title),[])
 exact=[m for m in mm if m['year']==r['year'] and r['year']]
 status='exact_title_year' if exact else 'same_title_year_needs_review' if mm else 'not_matched_by_title_candidate_missing'
 comparison.append(dict(r,normalized_title=title,match_status=status,matched_ids='|'.join(m['movie_id'] for m in exact or mm)))
save('mongolkino_feature_comparison.csv',comparison)
save('mongolkino_missing_candidates.csv',[r for r in comparison if r['match_status']=='not_matched_by_title_candidate_missing'],list(comparison[0]))
print(json.dumps({'archive_records':len(rows),'categories':dict(collections.Counter(r['category'] for r in rows)),
 'feature_comparison':dict(collections.Counter(r['match_status'] for r in comparison))},ensure_ascii=False,indent=2))
print('MISSING CANDIDATES',json.dumps([r for r in comparison if r['match_status']=='not_matched_by_title_candidate_missing'][:30],ensure_ascii=False))
