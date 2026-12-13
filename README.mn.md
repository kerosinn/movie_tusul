# Кино санал болгох AI төсөл

Үндсэн хэрэгжүүлэлт нь `movie_project.ipynb` файлд байна. VS Code эсвэл JupyterLab-д нээгээд **Tusul Movies** kernel сонгоно.

Киноны үйл явдлаар кирилл эсвэл латинаар хайхын тулд [хайлтын notebook](movie_search_hybrid.ipynb)-ийг нээнэ. Эхний кодын нүдийг нэг удаа ажиллуулаад дараагийн нүдний `query`-г өөрчилж ажиллуулахад эхний таван кино гарна. Өөр notebook дотроос `from movie_search_hybrid import Search` гэж оруулаад `engine = Search()`, дараа нь `engine.search("цаг хугацаагаар аялдаг кино")` гэж хайж болно. Асуулт бүрийн өмнөх болон шинэ байр [туршилтын хүснэгтэд](data/experiments/hybrid_search/query_ranks.csv), ерөнхий сэдвийн үнэлгээ [тусдаа хүснэгтэд](data/experiments/hybrid_search/topic_metrics.csv) бий.

Төслийн Python орчин `.venv/` дотор байрлана. Орчноо дахин тохируулах болон Jupyter нээх командууд

```powershell
.\setup_environment.ps1
.\start_jupyter.ps1
```

Эсвэл шууд JupyterLab нээж болно.

```powershell
.\.venv\Scripts\python.exe -m jupyterlab movie_project.ipynb
```

| Хэсэг | Агуулга |
|---|---|
| 1–2 | Тохиргоо, Python сангууд |
| 3 | Каталог унших, preprocessing, JSONL үүсгэх |
| 3.1–3.6 | Тоо, null/хоосон утга, жанр, тайлбарын хамралт, correlation matrix |
| 4–5 | Хүсэлтийн жишээ, хүний үнэлгээ, train/validation/test хуваалт |
| 6–7 | E5, EmbeddingGemma embedding, кино хайлт, RRF нэгтгэл |
| 8–9 | Хүний үнэлгээний хүснэгт, Precision@5, nDCG@5 |
| 10 | Хүсэлт–киноны үнэлгээгээр нэмэлт сургалт |
| 11 | Embedding нэмэлт сургалтын дараах харьцуулалт |
| 12–15 | PPT-ийн E5 агуулга + SVD хамтын шүүлтүүр + хосолмол туршилт |
| 16 | Тооцооны шалгалт, ажиллуулалтын бүртгэл |

Run All нь preprocessing, embedding, MovieLens дээрх SVD сургалт ба харьцуулалтыг дарааллаар ажиллуулна. `RUN_EMBEDDINGS`, `RUN_RATING_EXPERIMENT` тохиргоогоор хэсгүүдийг сонгоно. `data/experiments/relevance_labels.csv`-д 0, 1, 2 үнэлгээ өгөөд дахин ажиллуулбал чат хүсэлтийн чанарын харьцуулалт үүснэ. `RUN_TRAINING = True` үед хүн үнэлсэн train ба validation хосуудаар embedding загварын нэмэлт сургалт хийнэ.

`output/Hybrid_movie_recommendation_training.pptx`-ийн 5–9-р слайдын агуулга + SVD төлөвлөгөөг 12–15-р хэсэг хэрэгжүүлнэ. SVD төрлийн biased matrix factorization-ийг PyTorch-аар сургана. MovieLens дээр хэрэглэгч бүрийн хугацааны дарааллаар ойролцоо 80/10/10 хувааж, далд хэмжээс 50/100 ба давталт 20/50 тохиргоонуудыг validation дээр сонгоно. Агуулга, SVD, хосолмол аргуудын test Precision@10, Recall@10, nDCG@10 нэг ижил кандидат кинон дээр тооцогдоно. Хосолмол жинг validation дээр сонгоно. Монгол кинонд MovieLens үнэлгээ одоогоор байхгүй тул энэ offline туршилтын хүрээ нь үнэлгээтэй гадаад кинонууд юм.

EmbeddingGemma татахын өмнө Hugging Face дээр загварын лицензийг зөвшөөрч, эрхтэй бүртгэлээр нэвтэрнэ. https://huggingface.co/google/embeddinggemma-300m

Лиценз зөвшөөрсний дараа төслийн орчноос нэвтрэх команд

```powershell
.\.venv\Scripts\hf.exe auth login
```

`requirements.lock.txt` нь суулгаж шалгасан сангуудын хувилбаруудыг хадгалсан. `data/experiments/environment_check.json` нь Python, GPU болон гол сангуудын бодит шалгалтын үр дүн.

E5-ийн embedding функц нь киноны мэдээллээ параметрээр авч, corpus hash-аа дотроо тооцно. Kernel restart хийвэл Run All ашиглан cell-үүдийг дарааллаар ажиллуулна. EmbeddingGemma-ийн 401 алдаанд дээрх Hugging Face-ийн эрх, нэвтрэх алхмыг гүйцэтгэнэ. 3.1–3.6-р хэсэгт өгөгдлийн тооллого, хоосон утгын хүснэгт, жанрын график, тайлбарын хамралт болон тоон metadata-ийн корреляци гарна. Корреляци нь киноны embedding similarity-ээс өөр хэмжүүр.

## Өгөгдлийн файлууд

- `data/processed/master_movies_audited.csv` нь эх сурвалжийн мэдээлэлтэй үндсэн каталог.
- `data/processed/retrieval_movies.jsonl` нь notebook-оос бэлтгэсэн хайлтын оролт.
- `data/experiments/` нь хүсэлт–киноны үнэлгээ, хайлтын жишээ, харьцуулалт, ажиллуулалтын бүртгэл.
- `models/` нь нэмэлт сургалтаас үүсэх checkpoint-ууд.

Одоогийн каталогийн тайлбар, жанрын дутагдал болон эх сурвалжийн чанарын хязгаарыг `AUDIT.mn.md`, `TRAINING_READINESS.mn.md` тайлбарлана. Тэдгээрийн өмнөх тооллогын огноог харгалзана. Шинэ тооллого notebook-ийн cell-үүдэд харагдана.

## Өмнөх кодын байршил

Өмнөх 58 Python скриптийг `archive/scripts/` хавтаст хадгалсан. Эдгээр нь эх сурвалжаас мэдээлэл татах, өмнөх аудит, экспортын ажлууд. Өгөгдлийн үндсэн замыг шинэ байршилтай нь тохируулсан. Үндсэн notebook тэдгээрийг импортлохгүйгээр ажиллана.

Өмнөх preprocessing notebook `archive/notebooks/movie_preprocessing.ipynb`, өмнөх заавар `archive/docs/README.original.mn.md` дотор байна. Түүхэн скриптүүд audited каталогийг дахин бүтээхдээ сүүлд нэмсэн гар засваруудыг өөрчилж болдог тул ямар өөрчлөлт хийхийг нь уншиж ажиллуулна.

Төслийн үндсэн хавтаснаас хуучин шалгалтыг ажиллуулах жишээ

```powershell
python archive/scripts/validate_audit.py
```

Notebook болон dataset-ийн багцыг шинэчлэх команд

```powershell
python archive/scripts/package_dataset.py
```
