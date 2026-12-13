"""Pool fresh top-five results with the earlier six open-ended search topics."""
import random
from collections import defaultdict
import numpy as np
from movie_search_trial import OUT as PRIOR, TEST, read, write, ndcg
from movie_search_hybrid import OUT, Search


def pool(engine=None):
    if engine is None:
        engine = Search()
    labels = {(r["intent"], r["movie_id"]):int(r["grade"]) for r in read(PRIOR/"blind_review.csv")}
    rankings = []
    for r in read(PRIOR/"rankings.csv"):
        script = {"cyr_tuned":"cyr","latin_fused":"latin"}.get(r["method"])
        if script:
            rankings.append(dict(intent=r["intent"],script=script,method="previous",
                                 rank=r["rank"],movie_id=r["movie_id"]))
    fresh = {}
    for intent,cyr,latin in TEST:
        for script,q in (("cyr",cyr),("latin",latin)):
            for n,m in enumerate(engine.search(q),1):
                mid = m["movie_id"]
                rankings.append(dict(intent=intent,script=script,method="hybrid",rank=n,movie_id=mid))
                if (intent,mid) not in labels:
                    fresh[intent,mid] = dict(intent=intent,movie_id=mid,title=m["title"],
                                             overview=m["overview"],keywords=" / ".join(m["keywords"]))
    records = list(fresh.values())
    random.Random(77).shuffle(records)
    write(OUT/"topic_rankings.csv",rankings)
    if records:
        write(OUT/"topic_pool.csv",[dict(id=i,**r) for i,r in enumerate(records)])


def evaluate():
    labels = defaultdict(dict)
    for file in (PRIOR/"blind_review.csv",OUT/"topic_review.csv"):
        if file.exists():
            for r in read(file):
                labels[r["intent"]][r["movie_id"]]=int(r["grade"])
    groups = defaultdict(list)
    for r in read(OUT/"topic_rankings.csv"):
        groups[r["intent"],r["script"],r["method"]].append(labels[r["intent"]][r["movie_id"]])
    rows=[]
    for (intent,script,method),vals in groups.items():
        rows.append(dict(intent=intent,script=script,method=method,
                         exact=sum(v==2 for v in vals),related=sum(v>=1 for v in vals),
                         first_exact=int(vals[0]==2),ndcg=ndcg(vals,labels[intent].values())))
    write(OUT/"topic_metrics.csv",rows)


if __name__=="__main__":
    import sys
    if sys.argv[1]=="pool":
        pool()
    else:
        evaluate()

def check_local(engine):
    import csv
    from movie_search_hybrid import ROOT, normalize_title, rank
    with (ROOT/"local_search_queries.psv").open(encoding="utf-8-sig") as f:
        queries = list(csv.DictReader(f,delimiter="|"))
    rows=[]
    for r in queries:
        for script in ("cyr","latin"):
            feats = engine.features(r[script])
            target = np.flatnonzero(np.array(engine.titles)==normalize_title(r["title"]))
            def position(scores):
                return int(np.argsort(rank(scores))[target].min()+1)
            rows.append(dict(title=r["title"],query=r[script],script=script,
                             baseline_rank=position(feats[0]),
                             hybrid_rank=position(np.asarray(engine.weights[script])@feats)))
    write(OUT/"local_query_ranks.csv",rows)
def inspect_examples(engine):
    from movie_search_hybrid import normalize_title, rank
    examples = {"loop":"Groundhog Day", "space":"Gravity", "shark":"The Shallows",
                "escape":"Escape from Alcatraz", "child":"Finding Nemo", "bank":"Set It Off"}
    rows=[]
    for intent,cyr,latin in TEST:
        title=examples[intent]
        target=np.flatnonzero(np.array(engine.titles)==normalize_title(title))
        for script,q in (("cyr",cyr),("latin",latin)):
            features=engine.features(q)
            previous=np.argsort(rank(features[0]))
            hybrid=np.argsort(rank(np.asarray(engine.weights[script])@features))
            rows.append(dict(intent=intent,title=title,script=script,previous=int(previous[target].min()+1),
                             hybrid=int(hybrid[target].min()+1)))
    write(OUT/"diagnostic_ranks.csv",rows)
