"""Local Mongolian movie retrieval and independent known-title benchmark."""
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import torch
from safetensors.torch import load_file
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from torch import nn
from torch.nn import functional as F

from movie_search_trial import LETTERS, ROOT, make_converter, write
from movie_genre_filters import accepts, parse

OUT = ROOT / "data/experiments/hybrid_search"
CATALOG = ROOT / "data/processed/retrieval_movies.jsonl"
WEIGHTS = ROOT / "models/retrieval_20261204-005427_e5/trained_weights.safetensors"
ADAPTER = ROOT / "data/experiments/movie_search_trial/rank_adapter.pt"
CONFIG = OUT / "selection.json"
WORDS = re.compile(r"[а-яёөү]+")
PARTS = re.compile(r"[a-zа-яёөү]+", re.I)


def roman(text):
    return "".join(LETTERS.get(c, c) for c in text.lower()).replace("_", "")


def normalize_title(text):
    return " ".join(text.casefold().split())


def rank(scores):
    return np.argsort(-scores, kind="stable")


def reciprocal(scores):
    return 1 / (20 + np.argsort(rank(scores)))


def age_catalog_scope(query):
    text = " ".join(query.casefold().strip().split())
    adult = r"насанд хүрэгчд(?:ийн|эд зориулсан)"
    age = r"(?:21\s*\+|\+\s*21)"
    if re.fullmatch(rf"(?:{adult}(?: {age})?|{age} {adult})(?: кино(?:нууд)?)?", text):
        return "adult_section"
    if re.fullmatch(rf"{age}(?: кино(?:нууд)?)?", text):
        return "age_only"
    return None


def age_catalog(scope, limit):
    path = CATALOG.with_name("master_movies_audited.csv")
    movies = []
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            if row["age_rating_numeric"] != "21" or row["non_film_cue"].lower() == "true":
                continue
            if scope == "adult_section" and row["source_catalog_section"] != "Насанд хүрэгчдийн":
                continue
            movies.append(dict(movie_id=row["movie_id"], title=row["title"],
                               year=int(row["year"]) if row["year"].isdigit() else None,
                               catalog_group=row["catalog_group"], age_rating=21,
                               age_rating_raw=row["age_rating_label"],
                               overview=row["overview_best_available"] if row["plot_retrieval_allowed"].lower()=="true" else "",
                               genres=[g.strip() for g in row["genres_combined"].split("|") if g.strip()]))
    return sorted(movies, key=lambda m: (m["title"].casefold(), m["movie_id"]))[:limit]


def wants_school_romance(query):
    words = roman(query).replace("kh", "h")
    school = re.search(r"\bahlah\s+(?:surg|ang)|\bhigh[ -]school\b", words)
    romance = re.search(r"\b(?:hair\w*|durl\w*|romanti\w*|romance|love|uerh\w*|bolzo\w*)\b", words)
    excluded = re.search(r"\b(?:bish|gui|ugui|without|except|no|not)\b|\b(?:hair|durlal)gui\b", words)
    return bool(school and romance and not excluded)


def school_romance_evidence(movie):
    tags = set(movie["keywords"] or [])
    plot = (movie["overview"] or "").lower()
    school = any("high school" in tag for tag in tags) or re.search(
        r"ахлах (?:анг[иь]|сургуу?л)", plot)
    if not school:
        return 0
    teen_love = tags & {"high school romance", "teenage romance", "teenage love", "teen romance"}
    courtship = re.search(r"болзох|болзоо|дурла|үерх|анхны хайр|нууцхан хайр", plot)
    if teen_love and ("high school" in tags or courtship):
        return 3
    if courtship and ("high school" in tags or "өсвөр нас" in plot):
        return 2
    return int(bool(courtship or ("Романтик" in movie["genres"] and tags & {"crush", "love", "prom"})))


class Search:
    def __init__(self):
        OUT.mkdir(parents=True, exist_ok=True)
        self.movies = [json.loads(line) for line in CATALOG.read_text(encoding="utf8").splitlines()]
        self.titles = [normalize_title(m["title"]) for m in self.movies]
        catalog = [m["retrieval_text"] for m in self.movies]
        plots = [m["overview"] or m["title"] for m in self.movies]
        self.legacy = make_converter(catalog)
        self.freq = Counter()
        self.context = Counter()
        self.forms = defaultdict(set)
        for plot in plots:
            words = WORDS.findall(plot.lower())
            self.freq.update(words)
            self.context.update(zip(words, words[1:]))
        for word in self.freq:
            form = roman(word)
            for alias in (form, form.replace("h", "kh"), form.replace("ii", "i")):
                self.forms[alias].add(word)
        self.lex = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2,
                                   sublinear_tf=True, dtype=np.float32)
        self.matrix = self.lex.fit_transform(map(roman, catalog))
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = SentenceTransformer("intfloat/multilingual-e5-base", device=self.device,
                                        local_files_only=True, model_kwargs={"attn_implementation":"eager"})
        self.model.load_state_dict(load_file(WEIGHTS), strict=False)
        self.model.max_seq_length = 512
        self.adapter = nn.Sequential(nn.Linear(768,64,bias=False), nn.Tanh(), nn.Linear(64,768,bias=False))
        self.adapter.load_state_dict(torch.load(ADAPTER, map_location="cpu", weights_only=True))
        digest = hashlib.sha256(CATALOG.read_bytes() + WEIGHTS.read_bytes()).hexdigest()[:20]
        cache = OUT / f"index_{digest}.npz"
        if not cache.exists():
            docs = self.encode(catalog, "passage: ")
            overview = self.encode(plots, "passage: ")
            tmp = cache.with_suffix(".tmp")
            with tmp.open("wb") as f:
                np.savez(f, docs=docs, overview=overview)
            tmp.replace(cache)
        with np.load(cache) as saved:
            self.docs, self.plots = saved["docs"], saved["overview"]
        self.weights = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}

    def encode(self, texts, prefix):
        return self.model.encode([prefix+t for t in texts], prompt="", batch_size=8,
                                 normalize_embeddings=True, show_progress_bar=False)

    def convert(self, query):
        tokens = PARTS.findall(query.lower())
        candidates = []
        for token in tokens:
            if token.isascii():
                choices = sorted(self.forms.get(token, ()), key=lambda w:(-self.freq[w],w))[:12]
                candidates.append(choices or [self.legacy(token)])
            else:
                candidates.append([token])
        beam = [(0, [])]
        for choices in candidates:
            options = []
            for score, path in beam:
                for w in choices:
                    adjacent = self.context[path[-1], w] if path else 0
                    options.append((score + .25*np.log1p(self.freq[w]) + 2*np.log1p(adjacent), path+[w]))
            beam = sorted(options, reverse=True)[:12]
        return " ".join(beam[0][1])

    def features(self, query):
        latin = bool(re.search("[A-Za-z]", query))
        converted = self.convert(query) if latin else query
        old = self.legacy(query) if latin else query
        raw, old_q, q = self.encode([query, old, converted], "query: ")
        with torch.no_grad():
            x = torch.from_numpy(raw)
            delta = self.adapter(x)
            tuned = F.normalize(x + .18*delta/delta.norm().clamp_min(.18),dim=0).numpy()
        raw_scores = self.docs @ raw
        if latin:
            old_scores = .2/(61+np.argsort(rank(raw_scores))) + .8/(61+np.argsort(rank(self.docs @ old_q)))
        else:
            old_scores = self.docs @ tuned
        lexical = (self.matrix @ self.lex.transform([roman(query)]).T).toarray().ravel()
        return np.stack([reciprocal(s) for s in (old_scores,self.docs@q,self.plots@q,lexical)])

    def search(self, query, k=5):
        if not query.strip() or k <= 0:
            return []
        scope = age_catalog_scope(query)
        if scope:
            return age_catalog(scope, k)
        script = "latin" if re.search("[A-Za-z]",query) else "cyr"
        scores = np.asarray(self.weights.get(script,[1,0,0,0])) @ self.features(query)
        if wants_school_romance(query):
            evidence = np.fromiter((school_romance_evidence(m) for m in self.movies), dtype=int)
            scores += evidence * (np.ptp(scores) + 1e-6)
        title = normalize_title(query)
        exact = np.array([t == title for t in self.titles])
        scores += exact
        ordered = rank(scores)
        constraints = parse(roman(query))
        if any(constraints) and not exact.any():
            ordered = [i for i in ordered if accepts(self.movies[i], constraints)]
        return [self.movies[i] for i in ordered[:k]]


def benchmark(engine):
    with (ROOT/"search_queries.psv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f,delimiter="|"))
    assert len({r["title"] for r in rows}) == len(rows)
    details, selections = [], {}
    # Feature order: prior system, full-catalog dense, overview dense, lexical.
    candidates = [(1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1),
                  (1,1,1,1),(1,1,2,2),(1,0,2,1),(1,0,1,3),(2,1,1,1)]
    for script in ("cyr","latin"):
        features, targets = [], []
        for r in rows:
            q = r["query"] if script=="cyr" else roman(r["query"])
            features.append(engine.features(q))
            ids = np.flatnonzero(np.array(engine.titles)==normalize_title(r["title"]))
            assert len(ids), r["title"]
            targets.append(ids)
        def position(i, weights):
            scores = np.asarray(weights) @ features[i]
            return int(np.argsort(rank(scores))[targets[i]].min()+1)
        dev = [i for i,r in enumerate(rows) if r["split"]=="dev"]
        def dev_score(weights):
            ranks = np.array([position(i,weights) for i in dev])
            return np.mean(1/ranks), np.mean(ranks<=5)
        selected = max(candidates,key=dev_score)
        selections[script] = selected
        for i,r in enumerate(rows):
            details.append(dict(**r,script=script,baseline_rank=position(i,candidates[0]),
                                selected_rank=position(i,selected)))
    write(OUT/"query_ranks.csv",details)
    CONFIG.write_text(json.dumps(selections,indent=2))
    engine.weights = selections
    for script in selections:
        subset = [r for r in details if r["script"]==script and r["split"]=="test"]
        for key in ("baseline_rank","selected_rank"):
            ranks = np.array([r[key] for r in subset])
            print(script,key,"top1",sum(ranks==1),"top5",sum(ranks<=5),"of",len(ranks),
                  "MRR",round(np.mean(1/ranks),3))
    print("Selected weights",selections)
    return details
