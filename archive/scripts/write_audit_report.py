"""Write an evidence-backed audit handoff; no claim of exhaustive plot truth verification."""
import json,pathlib,csv,collections
from collect_dataset import OUT,ROOT
from prepare_dataset import read
P=OUT/'audit'
def j(name):return json.loads((P/name).read_text(encoding='utf-8'))
q=j('description_audit.json');repair=j('repair_summary.json');archive=j('archive_comparison_summary.json')
row=j('row_by_row_summary.json');detail=j('detail_enrichment_summary.json');duplicates=j('duplicate_identity_summary.json')
allq=q['by_group']['all'];mq=q['by_group']['mongolian'];fq=q['by_group']['foreign']
aud=read('master_movies_audited.csv');ready=read('recommendation_catalog.csv')
imdbmongol=sum(r['catalog_group']=='mongolian' and bool(r['imdb_average_rating']) for r in aud)
sample=read('audit/manual_review_sample.csv')
text=f'''# Dataset-ийн мөр бүрийн болон эх сурвалжийн аудит

2026-11-05. Аудитын суурь нь `master_movies.csv` дахь {len(aud):,} canonical бичлэг. Эх хувийг хадгалж, засвар/шалгалтын үр дүнг тусдаа файлд гаргасан.

**Дүгнэлт:** өгөгдөл утгын хайлтын эхний туршилтад ашиглагдах суурьтай боловч “кино бүрийн тайлбар зөв, бүрэн” гэж батлах боломжгүй. Эх сурвалж өөрөө буруу тайлбар, богино тайлбар, нэвтрүүлгийг кино гэж ангилсан алдаатай байна. LookTV-д тайлбар бий; жагсаалтын ба дэлгэрэнгүй metadata-г хоёуланг нь шалгасан.

## Шалгалтын бодит хамрах хүрээ

- Бүх {len(aud):,} мөрт урт, үгийн тоо, хоосон/орлуулагч текст, дан нэр, давхардал, жанр, ID, source metadata ба хэрэглээний статус гаргасан.
- Kinosan-ийн 942/942 дэлгэрэнгүй snapshot-ийг эх сурвалжийн мөрүүдтэй тулгасан.
- LookTV-ийн {detail['detail_records']:,} movie бичлэг бүрийн үндсэн asset ID-аар нийтэд нээлттэй дэлгэрэнгүйг хүссэн. Амжилттай хариу: {detail['detail_success']:,}. Амжилтгүй байвал мөрийн статусад тусад нь тэмдэглэсэн.
- Тайлбарын түүвэр: {len(sample)} өөр бичлэг (бүлэг тус бүрээс 15 санамсаргүй + 5 хамгийн богино), агуулгыг уншиж ангиллын бохирдол, сюжет дутуу болон сурталчилгааны кейсүүдийг шалгасан. Сонгосон алдааг анхдагч/албан ёсны эх сурвалжаар нэмж тулгасан.
- **Бүх 4,512 киноны үйл явдлын үнэнийг гараар, хөндлөнгийн эх сурвалжаар баталсан гэсэн үг биш.** `semantic_review_status` нь баталсан кейс ба шалгаагүй мөрийг ялгана. Үндсэн эх сурвалжийн яг ижил текст гэдэг нь текст үнэн гэдгийг дангаараа батлахгүй.

## Тайлбарын дүн — эх хувилбар

| Үзүүлэлт | Бичлэг |
|---|---:|
| Хоосон | {allq['records']-allq['nonempty']} |
| 1–19 тэмдэгт | {allq['under20']} |
| 20–79 тэмдэгт | {allq['20to79']} |
| 80+ тэмдэгт | {allq['80plus']} |
| Зөвхөн нэртэй тэнцэх | {allq['flags'].get('title_only',0)} |
| Зөвхөн тэмдэг/тоо | {allq['flags'].get('punctuation_or_number_only',0)} |
| Каталог/сурталчилгааны шинж илэрсэн | {allq['flags'].get('catalogue_or_marketing_text',0)} |

Шалгуурын бүлгүүд давхцана; тэдгээрийг нийлүүлж алдааны нийт тоо гэж үзэхгүй. 80 тэмдэгт бол зөвхөн бүтцийн босго, утгын чанарын баталгаа биш. Монгол бүлгийн {mq['records']} бичлэгээс {mq['under20']} нь 20 хүрэхгүй, {mq['20to79']} нь 20–79 тэмдэгт. Гадаад бүлгийн медиан {fq['length_median']} тэмдэгт тул олон тайлбар зөвхөн үйл явдлын эхлэлийг агуулна.

![Тайлбарын уртын бүтэц](data/processed/audit/description_coverage.png)

## Бодитоор илэрсэн кейсүүд

| Кино/бичлэг | Асуудал | Хийсэн зүйл |
|---|---|---|
| Cursed (2005), `looktv:69780` | Adventureland-ийн зуны ажлын парк дахь залуугийн тайлбар хуулсан. GetVideoAsset ч ижил буруу текст буцаасан. | Хэрэглэгчийн source-text-only шаардлагаар өмнөх assistant найруулгыг хассан. Miramax-ийн эхээс богино эшлэл, URL хадгалж, бүрэн synopsis биш тул review хэвээр үлдээсэн. Эх алдаатай текст `overview_raw`-д бий. |
| Coach Carter (2005) | Каталогт Драм/Түүхэн байсан, IMDb-ийн Biography/Drama/Sport дахь Sport өмнөх баяжуулалтад алдагдсан. | IMDb жанрыг тусдаа хадгалж, `genres_combined`-д Спортын нэмсэн. |
| The Accused (1988) | Өгүүлбэр нь “...бүх этгээд” гэж дундаасаа тасарсан. | Дэлгэрэнгүй API-тай тулгасан; цааш нөхөх шаардлагатай гэж тэмдэглэсэн. |
| Ах дүүс (2010) | Нүүр хувиргалт, жүжиглэлт, стильд өгсөн үнэлэлт давамгай; үйл явдал тодорхой биш. | Түүврийн агуулгын review note үлдээсэн. |
| Death at a Funeral (2010) | Дахин бүтээл гэдэг мэдээлэл, үзэхийг уриалсан текст давамгай. | Түүврийн note: үйл явдлыг баяжуулах шаардлагатай. |
| The Mummy Returns (2001) | Эртний эхлэл давамгай, гол орчин үеийн үйл явдал дутуу. | Сэдвийн хайлтад буруу жин өгөх эрсдэлтэй гэж тэмдэглэсэн. |
| Нэг биений хоёр зүрх / Хана 2 / Homies 2 | “УСК”, дан нэр зэрэг тайлбар биш утга. | Бүтцийн шүүлтүүрээр review-д оруулсан. |
| Монгол тулгатны 100 эрхэм / NEXT STOP | `Movie` төрөлтэй боловч нэвтрүүлэг/ёслолын бичлэг. | Нэрийн ийм шинжтэй {repair['non_film_title_cues']} бичлэгийг киноны цэвэр туршилтаас түр хассан; бүгдийг автоматаар устгаагүй. |

Эх сурвалж: [Cursed — Miramax](https://www.miramax.com/movie/Cursed/), [Adventureland — Miramax](https://www.miramax.com/movie/adventureland/). IMDb/каталогийн он зөрөхөд Miramax-ийн release талбарыг шууд хуулж солиогүй; энэ засвар зөвхөн баталгаажсан synopsis-д хамаарна.

## Ижил кино ба ижил тайлбар

- Нэр/оны эхний canonical нэгтгэл 116 давхар source бичлэгийг холбосон байсан; source ID-ууд хадгалагдсан.
- Audited canonical мөрүүдийн хооронд ижил LookTV asset ID-тай бүлэг: {duplicates['same_looktv_asset_groups']}; candidate IMDb ID давхардсан бүлэг: {duplicates['same_imdb_id_candidate_groups']}.
- Ижил стандартчилсан нэртэй {duplicates['same_normalized_title_groups']} бүлгийн {duplicates['same_title_rows']} бичлэг байна. Он өөр байвал remake, өөр бүтээл, эсвэл локал нээлтийн он байж болох тул хүчээр нэгтгээгүй.
- Стандартчилсан тайлбар давхардсан {q['exact_duplicate_description_groups']} бүлгийн {q['exact_duplicate_description_rows']} мөр байна. Үүнд `*` зэрэг орлуулагч утгууд орно. 80+ тэмдэгтийн стандартчилсан текстээр 33 бүлгийн 156 мөр давхардсан. Нэвтрүүлгийн нийтлэг танилцуулга, remake-ийн ижил тайлбар, жинхэнэ хуулалтын алдааг тусад нь шалгана.
- Жишээ: “47” нэртэй Kinosan мөрийн он хоосон, LookTV-д 2023 гэсэн бөгөөд тайлбар нь ижил байна. Он/таних тэмдгийг нэмж батлахаас өмнө давхардсан нэр дэвшигч хэвээр үлдээсэн.

## Монгол кино ба IMDb

Эх хувилбарын Монгол бүлэг: {mq['records']} бичлэг, {mq['imdb_ids']} IMDb candidate ID, {mq['imdb_ratings']} холбогдсон агрегат үнэлгээ. Үнэлгээтэй {mq['imdb_ratings']}-ээс {mq['imdb_votes_under100']} нь 100-аас цөөн саналтай. Энэ нь **дэлхий дээр зөвхөн тийм тооны Монгол кино IMDb үнэлгээтэй** гэсэн үг биш; манай холболтын хамрах хүрээний тоо.

Монгол кино IMDb үнэлгээ огт байхгүй биш. [Аравт](https://www.imdb.com/title/tt2245990/), [Баавгай болохсон](https://www.imdb.com/title/tt21605226/) үнэлгээтэй. “Баавгай болохсон”-ы Kinosan он 2024, IMDb-ийн original film он 2023 тул хатуу нэр/он matching өмнө нь холбож чадаагүй. Нэр, original title, synopsis-оор тулгаж audited файлд ID нэмсэн; локал оныг дарж солиогүй. Одоо audited Монгол бичлэгүүдийн {imdbmongol} нь агрегат үнэлгээтэй холбогдсон байна.

Үнэлгээ байхгүй үед 0 оноо гэж үзэхгүй. Монгол зөвлөмжийг IMDb оноонд заавал түшиглүүлэхгүй; эхлээд тайлбар/жанраар, дараа нь өөрийн бодит хэрэглэгчийн үнэлгээгээр сургана. Kinosan/IMDb/MovieLens үнэлгээ өөр утгатай тул нэг баганад шууд нийлүүлэхгүй.

## Шинэ эх сурвалж ба дутуу кино

[Монгол кино нэгтгэлийн албан ёсны архив](https://mongol-kino.mn/art)-аас 1,780 бүтээлийн мөр авсан. Үүнд 629 орчуулгын кино, 933 баримтат кино, түүхийн мэдээ зэрэг орсон тул бүгдийг Монгол уран сайхны кино гэж нэмээгүй.

Уран сайхны ангиллын 201 архивын бичлэгийг тулгаж, дэлгэрэнгүй хуудас бүрийг уншихад 188-д нь “Киноны агуулга” хэсэг олдсон. Нэр/оноор 64 таарсан, 4 нь он/нэрийг нягтлах, 133 нь стандартчилсан нэрээр таараагүй. Тэр 133 нэр дэвшигчийн {archive['with_explicit_plot']} нь explicit тайлбартай, {archive['plots_80plus']} нь 80+ тэмдэгттэй. Өөр нэр/бичгийн зөрүүг шалгахгүйгээр 133 бүгдийг шинэ кино гэж тооцоогүй.

Жишээ нэр дэвшигч: **Өв (1993), Их замын тоос (1985), Их төрийн голомт (2005), Далдхан заяа (2003), Удам (2002)**. `additional_mongolian_candidates.csv`-д эх URL, найруулагч, тайлбар, төстэй нэр болон inclusion статус бий.

Бусад шалгасан боломж:

| Эх сурвалж | Энэ шалгалтын үр дүн |
|---|---|
| ORI | Нүүр болон HTML нь JavaScript аппын бүрхүүл; энэ удаа ашиглах каталогийн экспорт авагдаагүй. |
| VOO | Нүүр нээгдсэн; robots.txt автомат таталтад Disallow: / байсан тул каталогийн бөөн таталтыг үргэлжлүүлээгүй. |
| TMDB | API key шаарддаг; key байхгүй тул API цуглуулалт хийгдээгүй. |
| Wowkino | Өмнөх нэг хуудас хадгалагдсан; бөөн таталтын хүсэлтүүд 403. |
| Univision | Шууд каталог авагдаагүй; LookTV provider нэрээр хүртээмж таамаглаагүй. |

## Хүлээлгэн өгөх файлууд

- **`data/processed/row_by_row_audit.csv`** — бүх {len(aud):,} мөрийн эх сурвалж, тулгалтын статус, IMDb, тайлбар, давхардал, ашиглах/хүлээх шийдвэр.
- **`data/processed/master_movies_audited.csv`** — эх утга + цэвэрлэсэн/зассан тайлбар + IMDb genre union + LookTV дэлгэрэнгүй түлхүүр үг/уран бүтээлчид.
- **`data/processed/recommendation_catalog.csv`** — үндсэн бүтцийн шалгалтаар үлдсэн {len(ready):,} мөр. Энэ нэр нь бүх synopsis үнэн гэж баталсан утгагүй.
- **`data/processed/movie_dataset_audited.sqlite`** — audited movie, row audit, эх сурвалж, reference үнэлгээ, archive candidate хүснэгтүүд; `recommended_movies` view нь шүүсэн хэсгийг өгнө.
- `data/processed/description_review_queue.csv` — бусад мөрийн шалтгаантай дараалал.
- `data/processed/duplicate_identity_review.csv`, `same_title_year_variants.csv`, `audit/exact_description_duplicates.csv` — ижил кино/тайлбарын нотолгоо.
- `data/processed/additional_mongolian_candidates.csv` — шинэ архивын 133 нэр дэвшигч.
- `data/processed/audit_changes.csv` — жанр болон сонгосон гар засварын эх сурвалжтай бүртгэл. LookTV-ээс нөхсөн уран бүтээлчдийн нотолгоо `cast_source`, `director_source`, `looktv_detail_evidence` талбарт байна.

LookTV detail-аас нэмж авсан жүжигчид: {detail['casts_added']:,}; найруулагч: {detail['directors_added']:,}; public keywords-тэй болсон canonical мөр: {detail['master_rows_with_public_keywords']:,}. Source ID ижил боловч хэлний хувилбар өөр байвал identity алдаа гэж шууд үзээгүй. Ижил хэлний plot/он зөрөхийг тусад нь review-д оруулсан.

**Дараагийн судалгааны шалгалт:** хайр, спорт, амжилт, урам зориг зэрэг Монгол өгүүлбэртэй query багц үүсгэж, зөв киноны хүлээгдсэн жагсаалтыг хүнээр тэмдэглүүлэн retrieval аргуудаа харьцуулна. Энэ аудит AI зөвлөмжийн нарийвчлалыг хэмжсэн туршилт биш.

## Хадгалсан өгөгдлөөс аудитын экспортыг дахин үүсгэх

```powershell
python repair_audit_catalog.py
python augment_audited_details.py
python audit_duplicate_identities.py
python build_row_audit.py
python export_audited_database.py
python validate_audit.py
python write_audit_report.py
python package_dataset.py
```

Энэ дараалал багцад байгаа snapshot-оос ажиллана. Шинээр source татахад `collect_dataset.py`, `collect_looktv_details.py`, `compare_archive.py`, `collect_archive_details.py`-г интернетийн хандалттай ажиллуулна. Chart үүсгэх optional script нь matplotlib шаарддаг. Нийтийн API болон веб бүтэц өөрчлөгдөх боломжтой тул мөрийн алдааг нуухгүй хадгална.
'''
if (P/'description_fill_summary.json').exists():
 fill=j('description_fill_summary.json');recheck=j('missing_description_recheck.json');primary=j('primary_evidence_attachment.json')
 update=f'''\n## 2026-11-06 — баталгаат эх сурвалжаас тайлбар нөхсөн шинэчлэлт

Монгол кино нэгтгэлийн explicit агуулгын хэсгээр нэр/он ижил **{fill['filled']} бичлэгийн** дан нэр/сул тайлбарыг нөхөв: Агуйн нууц (1969), Байлдааны даалгавар (1985), Хүний төлөө (1976), Тунгалаг тамир (1970). Эх текст `overview_raw`-д, шинэ текст `overview_clean`-д, URL болон өөрчлөлт `description_fill_changes.csv`-д хадгалагдсан. “Тунгалаг тамир” нь 1970–1973 оны бүх гурван ангийн ерөнхий агуулга тул `archive_multipart_scope_review` статустай, шүүсэн сургалтын хэсэгт ороогүй.

Нийт **{primary['attached_primary_plot_records']} бичлэгт** албан ёсны архивын тусдаа тайлбар, URL холбосон. `overview_best_available`, `overview_best_source` нь хайлтад ашиглах хамгийн сайн олдсон агуулга, түүний эх сурвалжийг өгнө. `primary_plot_comparison.csv` нь dataset ба архивын текстийг зэрэгцүүлдэг. Нэр/он таарсан нь бүх хувилбар, бүх үйл явдлыг гараар баталсан гэсэн утгагүй.

LookTV-ийн тайлбаргүй 88 бичлэгийг client-д заасан ISO 639-2 Монгол хэлний `language_code=mon`-оор дахин шалгав: **{recheck['checked']} хүсэлт, {recheck['returned_dot_only']} нь ганц цэг, {recheck['usable_80plus']} нь 80+ тэмдэгтийн тайлбар**, алдаа {recheck['errors']}. Нээлттэй metadata-аас олдоогүйг аппын бүх хувилбарт огт тайлбаргүй гэж дүгнээгүй. Энэ хэсэг review хэвээр, үйл явдал зохиож нөхөөгүй.

Одоогийн шүүсэн хэсэг **{fill['recommendation_rows']} мөр**, review хэсэг **{fill['review_rows']} мөр**. Дахин экспортлохдоо `augment_audited_details.py`-ийн дараа `fill_verified_descriptions.py`, `attach_primary_plot_evidence.py`, `compare_primary_plots.py`-г ажиллуулаад row audit, SQLite, validation, report-оо үүсгэнэ.
'''
 text+=update
if (P/'age21_metadata_policy.json').exists():
 age=j('age21_metadata_policy.json')
 text+=f'''\n## 2026-11-06 — хэрэглэгчийн тайлбар зохиохгүй, 21+ metadata-only шийдвэр

Тайлбаргүй 88 + зөвхөн тэмдэгтэй 76 = **{age['classification_only_rows']} бичлэг** бүгд source дээр `21+`, “Насанд хүрэгчдийн” хэсэгт байсан. Хэрэглэгч эдгээрт synopsis нөхөх шаардлагагүй гэж тодруулсан. Нэр, source ID, source age label, эх сурвалж хадгалагдсан; тайлбар зохиож/таамаглаж нэмээгүй. `age21_classification_only.csv`-д тусдаа гаргасан. `description_requirement=not_required_user_decision_21plus_metadata_only`, `plot_retrieval_allowed=false`. Эдгээрийг үйл явдлаар зөвлөмж сургах хэсэгт оруулаагүй.

`age_rating_numeric`, `age_rating_label`, `age_metadata_source` нь ерөнхий насны ангиллын шүүлтүүрт хэрэглэх metadata. Энэ нь чатботын функц хэрэгжсэн гэсэн үг биш. Source он нь `1900` гэж ирсэн **{age['suspected_year_1900']}** бичлэгийг он таамаглан солиогүй, suspected placeholder гэж тэмдэглэсэн.

Одоо статус: үндсэн бүтцийн шалгалтаар үлдсэн **{age['dataset_status_counts'].get('passes_basic_screen_not_semantically_verified',0)}**, цааш нягтлах **{age['dataset_status_counts'].get('review',0)}**, тайлбар шаардахгүй metadata-only **{age['classification_only_rows']}**. Анхны raw утгууд хадгалагдсан.

Хэрэглэгчийн дүрэм: тайлбарыг assistant зохиох, нэр/жанраас таамаглах, өөрийн найруулгаар орчуулахгүй. Зөвхөн олдсон эхийн текст ба URL. `Cursed`-ийн өмнөх Монгол найруулгыг идэвхтэй талбаруудаас хасаж, эхийн богино эшлэлтэй болгосон; бүрэн synopsis гэж тэмдэглээгүй.

Дахин үүсгэхдээ primary plot холбоосын алхмын дараа `enforce_source_only_text.py`, `apply_age_metadata_policy.py`-г ажиллуулаад row audit, SQLite, validation, report, ZIP-ээ үүсгэнэ.
'''
(ROOT/'AUDIT.mn.md').write_text(text,encoding='utf-8')
readme=ROOT/'README.mn.md';old=readme.read_text(encoding='utf-8')
notice='''> ШИНЭ АУДИТ: `AUDIT.mn.md`-г эхэлж уншина уу. Эх dataset хадгалагдсан; зассан ба мөр бүрийн тулгалттай хувилбар нь `data/processed/master_movies_audited.csv`, туршилтын шүүсэн хэсэг нь `recommendation_catalog.csv`. Бүх киноны үйл явдлыг хөндлөнгийн эх сурвалжаар бүрэн баталсан гэсэн үг биш.\n\n'''
if '> ШИНЭ АУДИТ:' not in old:readme.write_text(notice+old,encoding='utf-8')
print('Wrote',ROOT/'AUDIT.mn.md')
