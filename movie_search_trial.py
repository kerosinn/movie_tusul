"""Full-catalog Mongolian query normalization and hard-negative ranking trial."""
import csv
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import torch
from safetensors.torch import load_file
from sentence_transformers import SentenceTransformer
from torch import nn
from torch.nn import functional as F

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data/experiments"
PREV = DATA / "retrieval_benchmark_20261204-005427"
OUT = DATA / "movie_search_trial"
TEST = [
    ("escape", "Шоронгоос оргож эрх чөлөөгөө олох тухай кино", "shorongoos orgoj erh chuluuguu oloh tuhai kino"),
    ("space", "Сансарт ганцаараа үлдээд амьд гарахыг хичээдэг кино", "sansart gantsaaraa uldeed amid garahiig hicheedeg kino"),
    ("shark", "Далайд аварга загаснаас зугтаж амьд үлдэх кино", "dalaid avarga zagasnaas zugtaj amid uldeh kino"),
    ("loop", "Нэг өдөр дахин дахин давтагддаг кино", "neg udur dahin dahin davtagddag kino"),
    ("child", "Алга болсон хүүхдээ хайж байгаа эцэг эхийн тухай кино", "alga bolson huuhdee haij baigaa etseg ehiin tuhai kino"),
    ("bank", "Банк дээрэмдэхээр төлөвлөж буй багийн тухай кино", "bank deeremdeheer tuluvluj bui bagiin tuhai kino"),
]
LETTERS = dict(zip("абвгдеёжзийклмноөпрстуүфхцчшщъыьэюя", "a b v g d e yo j z i i k l m n o u p r s t u u f h ts ch sh shch _ i _ e yu ya".split()))


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def make_converter(texts):
    counts = Counter(re.findall(r"[а-яёөү]+", " ".join(texts).lower()))
    mapping = {}
    for word, _ in counts.most_common():
        roman = "".join(LETTERS.get(c, c) for c in word).replace("_", "")
        for alias in (roman, roman.replace("kh","h"), roman.replace("h","kh"),
                      roman.replace("ii","i"), roman.replace("u","o")):
            mapping.setdefault(alias, word)
    inverse = {v:k for k,v in LETTERS.items() if v!="_"}
    inverse.update(u="у", i="и", e="э", kh="х", y="й", w="в")
    parts = re.compile("|".join(sorted(inverse, key=len, reverse=True)))
    def convert(text):
        def word(match):
            raw=match[0].lower()
            return mapping.get(raw, parts.sub(lambda m: inverse[m[0]],raw))
        return re.sub("[A-Za-z]+",word,text)
    return convert


def run():
    OUT.mkdir(exist_ok=True)
    torch.manual_seed(42)
    movies=[json.loads(s) for s in (ROOT/"data/processed/retrieval_movies.jsonl").read_text(encoding="utf8").splitlines()]
    positions={m["movie_id"]:i for i,m in enumerate(movies)}
    labels=read(DATA/"relevance_labels.csv")
    texts={r["query_id"]:r["query_text"] for r in labels}
    judgments=defaultdict(dict)
    for r in labels+read(PREV/"plot_labels_additional.csv"):
        judgments[r["query_id"]][positions[r["movie_id"]]]=int(r["relevance"])
    convert=make_converter([m["retrieval_text"] for m in movies]+list(texts.values()))
    model=SentenceTransformer("intfloat/multilingual-e5-base",device="cuda",local_files_only=True,
                              model_kwargs={"dtype":torch.float32,"attn_implementation":"eager"})
    tail=load_file(ROOT/"models/retrieval_20261204-005427_e5/trained_weights.safetensors")
    assert set(tail).issubset(dict(model.named_parameters()))
    model.load_state_dict(tail,strict=False)
    model.max_seq_length=512
    def encode(lines):
        return torch.tensor(model.encode(lines,prompt="",batch_size=8,normalize_embeddings=True,
                                         show_progress_bar=False),device="cuda")
    print(torch.cuda.get_device_name(),len(movies),"films",flush=True)
    docs=encode(["passage: "+m["retrieval_text"] for m in movies])
    train_ids=sorted(texts)
    train_q=encode(["query: "+convert(texts[q]) for q in train_ids])
    triples=[]
    for j,q in enumerate(train_ids):
        if q in ("q005","q006"): continue
        grades=judgments[q]
        similarity=(docs@train_q[j]).cpu().numpy()
        for i,g in grades.items():
            negatives=sorted((p for p,v in grades.items() if v<g),key=lambda p:-similarity[p])[:4]
            triples.extend((j,i,p) for p in negatives)
    write(OUT/"hard_negatives.csv",[dict(query=train_ids[j],preferred=movies[i]["title"],preferred_id=movies[i]["movie_id"],lower=movies[p]["title"],lower_id=movies[p]["movie_id"],preferred_grade=judgments[train_ids[j]][i],lower_grade=judgments[train_ids[j]][p]) for j,i,p in triples])
    adapter=nn.Sequential(nn.Linear(768,64,bias=False),nn.Tanh(),nn.Linear(64,768,bias=False)).cuda()
    nn.init.zeros_(adapter[-1].weight)
    def adapt(x):
        delta=adapter(x)
        return F.normalize(x+0.18*delta/delta.norm(dim=1,keepdim=True).clamp_min(0.18),dim=1)
    def validation():
        with torch.no_grad():
            scores=(adapt(train_q)@docs.T).cpu().numpy()
        vals=[]
        for q in ("q005","q006"):
            grades=judgments[q]
            ranked=sorted(grades,key=lambda p:-scores[train_ids.index(q),p])[:5]
            vals.append(ndcg([grades[i] for i in ranked],grades.values()))
        return np.mean(vals)
    opt=torch.optim.AdamW(adapter.parameters(),lr=0.0005)
    history=[]
    best=validation()
    epoch_best=0
    checkpoint=OUT/"rank_adapter.pt"
    torch.save(adapter.state_dict(),checkpoint)
    for epoch in range(1,41):
        order=np.random.default_rng(42+epoch).permutation(len(triples))
        for start in range(0,len(order),64):
            j,i,p=np.asarray(triples)[order[start:start+64]].T
            loss=F.softplus(-20*(adapt(train_q[j])*(docs[i]-docs[p])).sum(1)).mean()
            opt.zero_grad();loss.backward();opt.step()
        val=validation()
        history.append(dict(epoch=epoch,validation=val))
        if val>best+1e-6:
            best,epoch_best=val,epoch
            torch.save(adapter.state_dict(),checkpoint)
        if epoch-epoch_best>=10: break
    write(OUT/"training.csv",history)
    adapter.load_state_dict(torch.load(checkpoint,weights_only=True))
    rows=[]; pool=set(); conversions=[]
    for key,cyr,latin in TEST:
        converted=convert(latin)
        conversions.append(dict(intent=key,latin=latin,automatic=converted,original_cyrillic=cyr))
        q=encode(["query: "+s for s in (cyr,latin,converted)])
        with torch.no_grad():
            base=(q@docs.T).cpu().numpy()
            tuned=(adapt(q)@docs.T).cpu().numpy()
        def fusion(scores):
            ranks=np.argsort(np.argsort(-scores,axis=1,kind="stable"),axis=1,kind="stable")
            return 0.2/(61+ranks[1])+0.8/(61+ranks[2])
        for method,scores in dict(cyr_base=base[0],cyr_tuned=tuned[0],latin_base=base[1],
                                  latin_fused=fusion(base),latin_tuned=tuned[1],latin_tuned_fused=fusion(tuned)).items():
            for rank,i in enumerate(np.argsort(-scores,kind="stable")[:5],1):
                rows.append(dict(intent=key,method=method,rank=rank,movie_id=movies[i]["movie_id"]))
                pool.add((key,int(i)))
    write(OUT/"rankings.csv",rows)
    write(OUT/"conversions.csv",conversions)
    pairs=sorted(pool);random.Random(197).shuffle(pairs)
    write(OUT/"blind_pool.csv",[dict(id=n,intent=k,title=movies[i]["title"],movie_id=movies[i]["movie_id"],overview=movies[i]["overview"]) for n,(k,i) in enumerate(pairs)])
    print("Training comparisons",len(triples),"selected epoch",epoch_best,"blind review pairs",len(pool),flush=True)


def ndcg(values,all_values):
    def dcg(v):return sum((2**g-1)/np.log2(i+2) for i,g in enumerate(v))
    ideal=dcg(sorted(all_values,reverse=True)[:5])
    return dcg(values)/ideal if ideal else 0


def evaluate():
    grades=defaultdict(dict)
    for r in read(OUT/"blind_review.csv"):
        grades[r["intent"]][r["movie_id"]]=int(r["grade"])
    groups=defaultdict(list)
    for r in read(OUT/"rankings.csv"):
        groups[(r["intent"],r["method"])].append(grades[r["intent"]][r["movie_id"]])
    details=[dict(intent=k,method=m,ndcg=ndcg(v,grades[k].values()),precision=np.mean(np.array(v)>0)) for (k,m),v in groups.items()]
    write(OUT/"metrics.csv",details)
    for m in sorted({r["method"] for r in details}):
        subset=[r for r in details if r["method"]==m]
        print(m,round(np.mean([r["ndcg"] for r in subset]),4),round(np.mean([r["precision"] for r in subset]),4))
