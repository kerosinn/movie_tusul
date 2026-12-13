"""Audit description usefulness with explicit flags, source coverage and review samples."""
import collections,csv,html,itertools,json,math,pathlib,random,re,statistics,unicodedata
from collect_dataset import OUT,save
from prepare_dataset import read,norm
R=read('master_movies.csv');A=OUT/'audit';A.mkdir(exist_ok=True)
def tokens(s):return re.findall(r'[^\W\d_]+',s.casefold(),re.U)
def normtext(s):return ' '.join(tokens(html.unescape(s)))
def percentile(v,p):
 v=sorted(v);return v[round((len(v)-1)*p)] if v else 0
rows=[];duplicate=collections.defaultdict(list);trigrams={};inverted=collections.defaultdict(list)
for r in R:
 text=r['overview'];clean=html.unescape(text).strip();tt=tokens(clean);flags=[]
 if not clean:flags.append('missing')
 elif len(clean)<20:flags.append('under_20_chars')
 elif len(clean)<80 or len(tt)<12:flags.append('limited_detail_under80chars_or12words')
 if clean and normtext(clean)==normtext(r['title']):flags.append('title_only')
 if re.fullmatch(r'[\W\d_]+',clean or 'a'):flags.append('punctuation_or_number_only')
 if re.search(r'тайлбар\s*(?:байхгүй|удахгүй)|no (?:description|overview)|coming soon|to be (?:added|announced)',clean,re.I):flags.append('placeholder_phrase')
 if re.search(r'\d+\s*сарын\s*\d+\s*[-–]?нд\s*(?:буун|гарн)|[₮]|түрээс(?:л|ийн)|subscribe|www\.|https?://|\bHD\b|\bIPTV\b',clean,re.I):flags.append('catalogue_or_marketing_text')
 if re.search(r'&(?:amp|quot|lt|gt|#\d+);',text):flags.append('html_entity_encoding')
 if re.search(r'<[^>]+>',text):flags.append('html_markup')
 cy=sum('\u0400'<=c<='\u04ff' for c in clean);la=sum(c.isascii() and c.isalpha() for c in clean)
 script='empty' if cy+la==0 else 'cyrillic_dominant' if cy/(cy+la)>=.8 else 'latin_dominant' if la/(cy+la)>=.8 else 'mixed'
 if script=='latin_dominant':flags.append('mostly_latin_script_review_for_mongolian_chat')
 if clean:duplicate[normtext(clean)].append(r)
 words=set(tt);tri={tuple(tt[i:i+3]) for i in range(max(0,len(tt)-2))}
 if len(clean)>=80:
  trigrams[r['movie_id']]=tri
  for t in tri:inverted[t].append(r['movie_id'])
 rows.append({'movie_id':r['movie_id'],'title':r['title'],'year':r['year'],'catalog_group':r['catalog_group'],
  'char_count':len(clean),'word_count':len(tt),'script_profile':script,'flags':'|'.join(flags),'overview':text,
  'overview_source':r['overview_source'],'imdb_id':r['imdb_id'],'imdb_rating':r['imdb_average_rating'],'imdb_votes':r['imdb_num_votes']})
exact=[]
for text,rr in duplicate.items():
 if len(rr)>1:
  for r in rr:exact.append({'movie_id':r['movie_id'],'title':r['title'],'year':r['year'],'group_size':len(rr),'description_key':text,'overview_source':r['overview_source']})
shared=collections.Counter()
for ids in inverted.values():
 if 2<=len(ids)<=20:
  shared.update(itertools.combinations(sorted(ids),2))
near=[];byid={r['movie_id']:r for r in R}
for (a,b),n in shared.items():
 if n<5:continue
 aa,bb=trigrams[a],trigrams[b];similarity=len(aa&bb)/len(aa|bb) if aa|bb else 0
 if .85<=similarity<1:
  near.append({'movie_a':a,'title_a':byid[a]['title'],'movie_b':b,'title_b':byid[b]['title'],'word_trigram_jaccard':round(similarity,4)})
def write(name,rr,fields=None):
 with (A/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields or list(rr[0]));w.writeheader();w.writerows(rr)
write('description_flags.csv',rows)
write('exact_description_duplicates.csv',exact,['movie_id','title','year','group_size','description_key','overview_source'])
write('near_description_duplicates.csv',near,['movie_a','title_a','movie_b','title_b','word_trigram_jaccard'])
summaries={}
for g in ['all','mongolian','foreign','unknown']:
 rr=rows if g=='all' else [r for r in rows if r['catalog_group']==g]
 lengths=[r['char_count'] for r in rr];ss=[r for r in rr if r['imdb_rating']]
 summaries[g]={'records':len(rr),'nonempty':sum(r['char_count']>0 for r in rr),'under20':sum(0<r['char_count']<20 for r in rr),
   '20to79':sum(20<=r['char_count']<80 for r in rr),'80plus':sum(r['char_count']>=80 for r in rr),
   'length_p10':percentile(lengths,.1),'length_median':percentile(lengths,.5),'length_p90':percentile(lengths,.9),
   'flags':dict(collections.Counter(f for r in rr for f in r['flags'].split('|') if f)),
   'scripts':dict(collections.Counter(r['script_profile'] for r in rr)),
   'imdb_ids':sum(bool(r['imdb_id']) for r in rr),'imdb_ratings':len(ss),'imdb_votes_under20':sum(int(r['imdb_votes'])<20 for r in ss),
   'imdb_votes_under100':sum(int(r['imdb_votes'])<100 for r in ss)}
samples=[];rng=random.Random(20261105)
for g in ['mongolian','foreign','unknown']:
 rr=[r for r in rows if r['catalog_group']==g]
 for r in rng.sample(rr,min(15,len(rr))):samples.append(dict(r,sample_reason='random_'+g))
 for r in sorted([r for r in rr if r['char_count']],key=lambda x:x['char_count'])[:5]:samples.append(dict(r,sample_reason='shortest_'+g))
write('manual_review_sample.csv',samples)
summary={'by_group':summaries,'exact_duplicate_description_groups':sum(len(rr)>1 for rr in duplicate.values()),
 'exact_duplicate_description_rows':len(exact),'near_duplicate_pairs_at_0_85':len(near),
 'method':'All rows structurally screened; length and script flags are heuristics, not semantic quality ratings. Manual sample is reproducible and stratified.'}
(A/'description_audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
print('\nMANUAL SAMPLE\n')
for r in samples:print(json.dumps({k:r[k] for k in ['movie_id','title','year','catalog_group','flags','overview','sample_reason']},ensure_ascii=False))
