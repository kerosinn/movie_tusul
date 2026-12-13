"""Create UI catalogue groups without inventing production countries or Netflix availability."""
import csv,json,collections,html,re,pathlib
from collect_dataset import OUT,save
from prepare_dataset import read,genres,norm

def main():
    kin=read('movies.csv'); look=read('looktv_catalog.csv'); matches=read('source_matches.csv')
    linked={x['looktv_id'] for x in matches}
    rows=[]
    for k in kin:
        rows.append({'movie_id':k['movie_id'],'title':k['title'],'year':k['year'],'catalog_group':'mongolian',
          'group_basis':'kinosan_mongolian_catalog','production_countries':'unknown','group_review':'source_context_not_country_verified',
          'genres':k['genres'],'overview':k['overview'],'source_url':k['source_url'],'netflix_availability':'unknown'})
    foreign_packages={'SVOD_HOLLYWOOD','SVOD_RUSSIA','SVOD_ASIA'}
    for l in look:
        if l['content_type']!='movie' or l['looktv_id'] in linked: continue
        if l['mongolia_package']=='True' or l.get('mongolian_category')=='True':
            group,basis='mongolian','looktv_mongolian_category_or_package'
        elif foreign_packages.intersection(l['package_ids'].split('|')):
            group,basis='foreign','looktv_foreign_package'
        else: group,basis='unknown','insufficient_origin_evidence'
        rows.append({'movie_id':'looktv:'+l['looktv_id'],'title':l['title'],'year':l['year'],'catalog_group':group,
          'group_basis':basis,'production_countries':'unknown','group_review':'source_context_not_country_verified',
          'genres':genres(l['genres']),'overview':l['overview'],'source_url':l['source_url'],'netflix_availability':'unknown'})
    save('catalog_with_groups.csv',rows)
    save('foreign_catalog.csv',[r for r in rows if r['catalog_group']=='foreign'],list(rows[0]))
    save('origin_review_queue.csv',[r for r in rows if r['catalog_group']=='unknown'],list(rows[0]))
    # Preserve only the single user-requested page as unverified source assertions.
    p=pathlib.Path('data/raw/wowkino_page.html')
    if p.exists():
        s=p.read_text(encoding='utf-8')
        title=re.search(r'<h1[^>]*>(.*?)</h1>',s,re.S)
        text=html.unescape(re.sub('<[^>]+>',' ',title.group(1))) if title else ''
        duration=re.search(r'<dt>Runtime</dt><dd>(.*?)</dd>',s,re.S)
        rating=re.search(r'<dt>TMDB Rating</dt><dd>(.*?)</dd>',s,re.S)
        tags=re.search(r'<dt>Genres</dt><dd>(.*?)</dd>',s,re.S)
        gg=re.findall(r'>([^<>]+)</a>',tags.group(1)) if tags else []
        story=re.search(r'<div class="single-storyline">(.*?)</div>',s,re.S)
        overview=html.unescape(re.sub('<[^>]+>',' ',story.group(1))).strip() if story else ''
        def clean(x): return html.unescape(re.sub('<[^>]+>',' ',x.group(1))).strip() if x else ''
        save('wowkino_unverified.csv',[{'title_as_reported':text,'runtime_as_reported':clean(duration),
          'tmdb_rating_as_reported':clean(rating),'genres_as_reported':'|'.join(g for g in gg if g!='ХАДМАЛ'),
          'subtitle_language_tag':'ХАДМАЛ' if 'ХАДМАЛ' in gg else '',
          'overview_as_reported':overview,'source_url':'https://wowkino.chat/subbed-22/2026-m-00-1573-02.html',
          'verification_status':'unverified_excluded_from_training','imdb_id':'','tmdb_id':''}])
    summary={'groups':dict(collections.Counter(r['catalog_group'] for r in rows)),
      'classification':'Catalogue source/package groups for UI, not verified production country.',
      'netflix':'All unknown; no Netflix catalogue or availability was obtained.',
      'wowkino':'One requested page extracted as unverified assertions only; excluded from main catalogue.',
      'imdb':'Official dataset schema verified; no IMDb dataset downloaded or IDs matched yet.'}
    (OUT/'catalog_groups_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
