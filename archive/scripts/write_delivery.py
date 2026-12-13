"""Write a current, count-backed Mongolian handoff; replace outdated snapshot notes."""
import json,pathlib
from collect_dataset import OUT,ROOT
q=json.loads((OUT/'master_quality.json').read_text(encoding='utf-8'))
g=q['catalog_groups'];missing=q['missing_fields']
text=f'''# Монгол / Гадаад киноны судалгааны dataset

2026-11-05-ны цуглуулалтын үр дүн. Үндсэн файл: `data/processed/master_movies.csv`. Өмнөх 500 бичлэгийн хязгаарыг арилгаж, Монгол болон гадаад киноны хамрах хүрээг нэмсэн.

## Бодитоор хийсэн ажил

- Kinosan жагсаалтын {q['kinosan_index_rows']} ID-гийн {q['kinosan_detail_rows']} дэлгэрэнгүйг татсан. Үлдсэн ID: {len(q['kinosan_detail_missing_ids'])}.
- LookTV-ийн {q['looktv_all_catalog_rows']} каталогийн бичлэгээс {q['looktv_movie_records']} movie төрлийн бичлэгийг киноны санд ашигласан. Цувралыг үндсэн киноны хүснэгтэд оруулаагүй.
- Нийт {q['source_movie_rows']} эх сурвалжийн киноны бичлэгийг нэр/оноор нэгтгэж {q['master_movie_records']} canonical бичлэг болгосон. {q['merged_source_records']} давхар эх сурвалжийн бичлэг холбогдсон. Энэ нь киноны таних тэмдгийг бүгдийг гараар баталгаажуулсан гэсэн үг биш.
- Бүлэг: Монгол {g.get('mongolian',0)}, Гадаад {g.get('foreign',0)}, шалгах шаардлагатай {g.get('unknown',0)}. Улсыг мэдэхгүй киног хүчээр Гадаад гэж ангилаагүй.
- IMDb-ийн албан ёсны нэр/он/жанр, агрегат үнэлгээний файлыг татаж, {q['imdb_unique_exact_title_year_candidates']} нэр дэвшигч ID холбоос, {q['imdb_with_aggregate_rating']} агрегат үнэлгээ нэмсэн.
- Wikidata-ийн Монгол/БНМАУ-ын 466 киноны бүтэцтэй мэдээллийг татсан. Дараа нь IMDb ID-аар бусад улсын metadata-г нэмэлтээр авч, нийт {q.get('wikidata_matched_movie_candidates',0)} canonical бичлэгтэй холбосон; үүнээс {q.get('wikidata_country_records',0)} нь улсын мэдэгдэлтэй.
- MovieLens-ийн 100,836 жинхэнэ үнэлгээтэй 2018 оны reference санг татсан. Үүнээс манай киноны ID-тай холбогдсон {q['matched_movielens_ratings']} үнэлгээ, {q['matched_movielens_users']} хэрэглэгч, {q['matched_movielens_movies']} кино байна. Монгол хэрэглэгчдийн өгөгдөл гэж үзэхгүй.

## Ашиглах файлууд

| Файл | Зориулалт |
|---|---|
| `master_movies.csv` | Нэгтгэсэн үндсэн киноны сан |
| `movies_mongolian.csv` | Монгол сонголтын бичлэгүүд |
| `movies_foreign.csv` | Гадаад сонголтын бичлэгүүд |
| `movies_unknown.csv` | Ангиллыг шалгах хэсэг |
| `master_sources.csv` | Canonical кино ба эх сурвалжийн ID/URL холбоос |
| `master_review_queue.csv` | IMDb олон таарах, хугацаа эсвэл ангиллын зөрүүтэй бичлэгүүд |
| `imdb_matches.csv` | IMDb ID тааруулалтын арга ба статус |
| `ratings_movielens_matched.csv` | Reference хэрэглэгчдийн бодит үнэлгээг таарсан кинонд холбосон хүснэгт |
| `training_catalog.csv` | 20+ тэмдэгтийн тайлбартай, зөрүүний queue-д ороогүй эхний текстийн туршилтын хэсэг |
| `movie_dataset.sqlite` | `movies`, `movie_sources`, `movie_genres`, `ratings_movielens` хүснэгттэй бэлэн локал өгөгдлийн сан |
| `master_quality.json` | Бодит тоо, дутуу талбар, эх сурвалжийн хамрах хүрээ |
| `validation.json` | 16 автомат бүтцийн болон эх сурвалжтай тулгасан шалгалтын үр дүн |
| `wowkino_unverified.csv` | Өгсөн нэг Wowkino хуудсын мэдээлэл, үндсэн сургалтын санд ороогүй |

CSV нь UTF-8 BOM; олон утгатай жанр/уран бүтээлч/ID-г `|`-аар тусгаарласан. IMDb үнэлгээ, саналын тоо тусдаа; хэрэглэгчийн үнэлгээтэй холихгүй. `ratings.csv` нь өөрийн аппын үнэлгээнд зориулсан хоосон бүтэц бөгөөд MovieLens хүснэгтээс тусдаа.

## Чанарын бодит хязгаар

Он дутуу {missing['year']}, жанр дутуу {missing['genres']}, тайлбар дутуу {missing['overview']}, найруулагч дутуу {missing['director']}, жүжигчин дутуу {missing['cast']} бичлэг байна. {q['text_similarity_ready']} бичлэг тайлбарын уртын эхний шалгуурыг хангана; энэ нь гараар хийсэн агуулгын чанарын үнэлгээ биш.

Нэрийг NFC/casefold, тэмдэгт/зай арилгах болон English trailing article стандартчиллаар тулгаж, он ижил үед нэгтгэсэн. IMDb ижил нэр/онд олон бүтээлтэй бол автоматаар ID оноогоогүй. Эх сурвалж ба IMDb хугацаа 15 минутаас илүү зөрвөл холболтыг review queue-д оруулсан. Ижил нэр/онтой өөр бүтээл, өөр хувилбар/эвлүүлэг үлдэх боломжтой; source ID-ууд хадгалагдсан.

Монгол/Гадаад нь Kinosan каталог, LookTV-ийн Монгол/Холливуд/Ази/Орос ангилал/багц болон таарсан Wikidata улсын мэдэгдэлд тулгуурлана. `classification_status` нь нотолгооны түвшнийг хадгална. Эхний Wikidata асуулга Монгол/БНМАУ-ыг шүүсэн; IMDb ID-аар татсан нэмэлт асуулга бүх улсыг хамарсан. `production_countries` нь эх сурвалжийн мэдэгдэл бөгөөд бүрэн байдлыг батлахгүй. Монголтой хамтарсан бүтээлийг улсын мэдэгдэлд Монгол орсон үед Монгол сонголтод хамруулсан.

## Авагдаагүй эх сурвалж

- Wowkino-ийн sitemap, REST, нүүр хуудасны хүсэлт 403 Forbidden буцаасан. Үүнийг давж нэвтрээгүй. Өмнө өгсөн нэг хуудас уншигдсан бөгөөд тусад нь хадгалсан. Тэндхийн “TMDB Rating”-ийг IMDb гэж нэрлээгүй; `ХАДМАЛ`-ыг жанр болгоогүй.
- Univision-ийн нийтийн каталогийн хуудас аппын HTML бүрхүүл буцаасан; шууд каталог авагдаагүй. LookTV-ийн `contentProvider=Univision` нь Univision-д одоо байгаа гэсэн баталгаа биш.
- Netflix-ийн одоогийн, бүс нутгийн хүртээмж авагдаагүй. Бүх `on_netflix=unknown`. Netflix нь Монгол/Гадаад улсаас тусдаа платформын шүүлтүүр.
- TMDB албан ёсны API нь key шаарддаг. Key өгөөгүй тул credential таамаглаж эсвэл хамгаалалт давж ашиглаагүй.

## Дахин ажиллуулах

Python 3.10+, стандарт сангууд хангалттай. Сүлжээ шаардсан алхамд интернетийн зөвшөөрөл хэрэгтэй.

```powershell
python -u collect_dataset.py --max-details 2000
python -u collect_wikidata.py
python download_reference.py
python -u match_imdb.py
python prepare_dataset.py
python extend_catalog.py
python build_master.py
python -u collect_wikidata_by_imdb.py
python apply_wikidata_bridge.py
python export_database.py
python write_delivery.py
python validate_master.py
python package_dataset.py
```

IMDb `title.basics.tsv.gz` файл `data/reference`-д локал хадгалагдсан, ZIP багцад том эх файлыг оруулаагүй. Багцад filtered IMDb metadata, MovieLens-ийн эх файл ба README бий. Cache нь хүсэлт бүрийн JSON болон `data/requests.jsonl` provenance-той. Cache ашиглах үед шинэчлэгдсэн каталог автоматаар татагдахгүй; шинэ snapshot авах бодлогыг тусад нь сонгоно.

## Эх сурвалж, ашиглах нөхцөл

- Kinosan: https://www.kinosan.mn/allMovie ; нөхцөл https://www.kinosan.mn/terms
- LookTV: https://looktv.mn/ ; dataset-д metadata endpoint ба source ID хадгалсан.
- IMDb: https://data.imdb.com/non-commercial-datasets/ ; хувийн/арилжааны бус хэрэглээний нөхцөл үйлчилнэ. IMDb reference файлын нийт агрегатыг MovieLens-ийн хувь хүний үнэлгээтэй холихгүй.
- Wikidata: https://www.wikidata.org/wiki/Wikidata:Licensing ; бүтэцтэй өгөгдөл CC0.
- MovieLens: https://grouplens.org/datasets/movielens/latest/ ; `data/reference/movielens_README.txt` дахь лиценз, эшлэлийг дагана. Энэ бол 2018 оны development snapshot, сүүлийн үеийн Монгол хэрэглэгчийн туршилтыг орлохгүй.

Kinosan/LookTV metadata-ийн нээлттэй дахин түгээх лиценз баталгаажаагүй. Энэ багц нь локал судалгааны зориулалттай; нийтэд тавих апп/GitHub-д агуулга дахин нийтлэх хүрээг эх сурвалж эзэмшигчтэй тохирно. Захиа илгээгээгүй; `DATA_REQUEST.mn.md` нь бэлэн бичвэр.
'''
(ROOT/'README.mn.md').write_text(text,encoding='utf-8')
print('Updated README with current validated counts.')
