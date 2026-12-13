"""Apply individually researched country statements; preserve source provenance."""
import datetime,json
from collect_dataset import save,OUT
from prepare_dataset import read

# Explicit country statements from the cited pages, not inferred from studio/language.
evidence=[
 ('looktv:56071','United States|Canada','https://en.wikipedia.org/wiki/300_(film)'),
 ('looktv:66197','United Kingdom|United States','https://catalog.afi.com/Catalog/moviedetails/55800'),
 ('looktv:56063','United States','https://en.wikipedia.org/wiki/2_Fast_2_Furious'),
 ('looktv:251298','United States','https://en.wikipedia.org/wiki/1992_(film)'),
 ('looktv:75266','United States','https://watch.afi.com/movie/hollow-man-ii'),
 ('looktv:423596','North Macedonia|Hungary|Bulgaria|Croatia','https://sitgesfilmfestival.com/en/film/2024/john-vardar-vs-galaxy'),
 ('looktv:197112','United States','https://en.wikipedia.org/wiki/Justice_League:_Crisis_on_Infinite_Earths'),
 ('looktv:172045','United States','https://en.wikipedia.org/wiki/Justice_League:_Crisis_on_Infinite_Earths'),
 ('looktv:177914','United States','https://en.wikipedia.org/wiki/Justice_League:_Crisis_on_Infinite_Earths'),
 ('looktv:86474','United States','https://en.wikipedia.org/wiki/King_Tweety'),
 ('looktv:511598','United States','https://en.wikipedia.org/wiki/Metalocalypse:_Army_of_the_Doomstar'),
 ('looktv:510999','Brazil','https://www.adorocinema.com/filmes/filme-1000041527/'),
 ('looktv:430101','United States','https://thetvdb.com/movies/one-mile-chapter-one'),
 ('looktv:438506','United Kingdom|United States','https://www.imdb.com/title/tt34890320/'),
 ('looktv:447261','China','https://www.fareastfilm.com/archivi/FEFJ/files/2026/AllTheFilmsAtAGlance_2026.pdf'),
 ('kinosan:2441','Mongolia|France|Switzerland|Qatar','https://firsthandfilms.ch/if-only-i-could-hibernate/'),
 ('looktv:225405','United States','https://thetvdb.com/movies/aladdin-and-the-king-of-thieves'),
 ('looktv:173648','United States','https://en.wikipedia.org/wiki/Bad_Asses'),
 ('looktv:228724','United States','https://en.wikipedia.org/wiki/Cinderella_III:_A_Twist_in_Time'),
 ('looktv:130672','United States','https://en.wikipedia.org/wiki/Tarzan_II'),
 ('looktv:137484','United States','https://www.moviemeter.com/movies/animation/tom-jerry-back-to-oz'),
 ('kinosan:1240','Mongolia','https://www.wikidata.org/wiki/Q20609650'),
]
movies=read('master_movies_audited.csv');lookup={m['movie_id']:m for m in movies}
changes=read('metadata_fill_changes.csv');sources=read('master_sources.csv');updates=[]
for mid,countries,url in evidence:
 m=lookup[mid]
 if m['production_countries']:continue
 m['production_countries']=countries;m['production_countries_source']=url
 m['production_country_verification']='individual_country_statement_title_year_checked'
 m['catalog_group']='mongolian' if 'Mongolia' in countries.split('|') else 'foreign'
 m['classification_status']='production_country_from_attributed_individual_search'
 m['classification_basis']+='|individual_country_source'
 note=''
 if mid=='looktv:447261':note='Country conflict: Indonesian LSF lists Hongkong; FEFF 2026 festival catalogue lists China. China retained from festival; conflict preserved.'
 if mid=='looktv:225405':note='Wikidata additionally lists Australia and Japan; manual country source TheTVDB lists United States. Additional countries not independently confirmed.'
 if mid=='looktv:438506':note='IMDb lists United Kingdom and United States; Wikipedia lists United States only. More complete IMDb statement retained.'
 m['production_country_review_note']=note
 change={'movie_id':mid,'title':m['title'],'field':'production_countries','old_value':'','new_value':countries,'source_url':url,'identity_check':'Individual web research: title/year and explicit country statement; source conflicts retained in production_country_review_note','retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 changes.append(change);updates.append(change)
 if not any(s['movie_id']==mid and s['source_url']==url for s in sources):
  sources.append({'movie_id':mid,'source_id':'country_research:'+mid,'title':m['title'],'year':m['year'],'source_url':url})
fields=list(dict.fromkeys(k for m in movies for k in m))
for m in movies:
 for k in fields:m.setdefault(k,'')
save('master_movies_audited.csv',movies,fields)
save('metadata_fill_changes.csv',changes)
save('individual_country_search_changes.csv',updates,list(changes[0]))
save('master_sources.csv',sources)
save('missing_country_movies.csv',[m for m in movies if not m['production_countries']],fields)
for name,status in [('recommendation_catalog.csv','passes_basic_screen_not_semantically_verified'),('description_review_queue.csv','review'),('age21_classification_only.csv','metadata_only_no_plot_required_user_21plus')]:
 save(name,[m for m in movies if m['description_screening_status']==status],fields)
print(json.dumps({'countries_filled':len(updates),'missing_country_remaining':sum(not m['production_countries'] for m in movies),'synopses_generated':0}))
