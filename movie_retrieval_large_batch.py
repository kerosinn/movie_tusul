"""Train query-side residual adapters over locally cached frozen movie embeddings."""
import csv
import json
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data/experiments"
PREVIOUS = DATA / "retrieval_benchmark_20261204-005427"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def evaluate(score, judgments, candidates):
    ranked = candidates[np.argsort(-score[candidates], kind="stable")[:5]]
    grades = np.array([judgments[int(i)] for i in ranked])
    ideal = np.array(sorted(judgments.values(), reverse=True)[:5])
    discount = np.log2(np.arange(2, 7))
    maximum = ((2**ideal-1)/discount).sum()
    return ((2**grades-1)/discount).sum()/maximum, (grades>0).mean()


def run_adapter_experiment():
    assert torch.cuda.is_available()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out = DATA / ("adapter_" + stamp)
    out.mkdir()
    movies = [json.loads(line) for line in (ROOT/"data/processed/retrieval_movies.jsonl").read_text(encoding="utf8").splitlines()]
    pos = {m["movie_id"]: i for i,m in enumerate(movies)}
    ids = [f"catalog_{i:02d}" for i in range(1,25)] + [f"q{i:03d}" for i in range(1,9)]
    judgments = {q:{} for q in ids}
    splits = {}
    for r in read(PREVIOUS/"catalog_labels.csv"):
        q = r["query_id"]
        judgments[q][pos[r["movie_id"]]] = int(r["relevance"])
        splits[q] = r["split"]
    # Keep script variants of the school-romance query together.
    for q,split in zip(ids[24:], ["train","train","train","train","validation","test","test","test"]):
        splits[q] = split
    for r in read(DATA/"relevance_labels.csv")+read(PREVIOUS/"plot_labels_additional.csv"):
        judgments[r["query_id"]][pos[r["movie_id"]]] = int(r["relevance"])
    pairs = [(ids.index(r["query_id"]),pos[r["movie_id"]],int(r["relevance"])) for r in read(PREVIOUS/"training_pairs.csv")]
    plot_pairs = [(ids.index(q),i,g) for q in ids[24:] if splits[q]=="train" for i,g in judgments[q].items()]
    pairs += plot_pairs
    write(out/"training_pairs.csv",[dict(query_id=ids[q],movie_id=movies[i]["movie_id"],relevance=g) for q,i,g in pairs])
    device="cuda"
    print(torch.cuda.get_device_name(),len(pairs),"training pairs, batch 64, maximum 40 epochs",flush=True)
    metrics, history, selection = [], [], {}
    for key, model_id in [("e5","intfloat/multilingual-e5-base"),("gemma","google/embeddinggemma-300m")]:
        torch.manual_seed(42)
        meta=next(p for p in DATA.glob("embedding_*_metadata.json") if json.loads(p.read_bytes())["model_id"]==model_id)
        cache=DATA/("embeddings_"+meta.name.split("_")[1]+".npz")
        with np.load(cache,allow_pickle=False) as z:
            assert list(z["movie_ids"])==list(pos)
            docs=torch.tensor(z["embeddings"],device=device)
        base=torch.tensor(np.load(PREVIOUS/(key+"_baseline_scores.npy")),device=device)
        # Recover original query vectors from the full cosine-score matrix and check reconstruction.
        gram=docs.T.double()@docs.double()
        queries=torch.linalg.solve(gram,docs.T.double()@base.T.double()).T.float()
        error=(queries@docs.T-base).abs().max().item()
        assert error < 0.0001,error
        def measure(scores, split):
            scores=scores.detach().cpu().numpy()
            results=[]
            for j,q in enumerate(ids):
                if splits[q]!=split: continue
                pool=np.array(sorted(judgments[q]))
                ndcg,precision=evaluate(scores[j],judgments[q],pool)
                results.append(dict(query=q,task="plot_pool" if q.startswith("q") else "genre",ndcg=float(ndcg),precision=float(precision)))
            return results
        def selection_score(rows):
            return np.mean([r["ndcg"] for r in rows])
        best=selection_score(measure(base,"validation"))
        best_epoch=0
        adapter=nn.Sequential(nn.Linear(768,64,bias=False),nn.Tanh(),nn.Linear(64,768,bias=False)).cuda()
        nn.init.zeros_(adapter[-1].weight)
        path=out/(key+"_adapter.pt")
        torch.save(adapter.state_dict(),path)
        opt=torch.optim.AdamW(adapter.parameters(),lr=0.001,weight_decay=0.01)
        def adapt(x):
            delta = adapter(x)
            return F.normalize(x + 0.18 * delta / delta.norm(dim=1, keepdim=True).clamp_min(0.18), dim=1)
        by_query = {}
        for q,i,g in pairs:
            by_query.setdefault(q, []).append((i,g))
        comparisons = [(q,i,j) for q,items in by_query.items() for i,g in items for j,h in items if g>h]
        triplets=np.array(comparisons)
        for epoch in range(1,41):
            losses=[]
            for batch in np.random.default_rng(42+epoch).choice(len(triplets), 64*16, replace=False).reshape(-1,64):
                q,i,j=triplets[batch].T
                query=adapt(queries[q])
                margin = (query * (docs[i]-docs[j])).sum(1)
                loss=F.softplus(-20*margin).mean()
                opt.zero_grad();loss.backward();opt.step()
                losses.append(loss.item())
            with torch.no_grad():
                val=selection_score(measure(adapt(queries)@docs.T,"validation"))
            history.append(dict(model=key,epoch=epoch,loss=np.mean(losses),validation=val))
            if val>best+1e-6:
                best,best_epoch=val,epoch
                torch.save(adapter.state_dict(),path)
            if epoch-best_epoch>=10: break
        adapter.load_state_dict(torch.load(path,weights_only=True))
        with torch.no_grad():
            tuned=adapt(queries)@docs.T
        for label,scores in [("base",base),("adapter",tuned)]:
            for split in ("validation","test"):
                for r in measure(scores,split):metrics.append(dict(model=key+"_"+label,split=split,**r))
        selection[key]=dict(best_epoch=best_epoch,epochs_run=epoch,validation=float(best),reconstruction_max_error=error)
        print(key,selection[key],flush=True)
        write(out/"history.csv",history);write(out/"metrics.csv",metrics)
    write(out/"summary.csv",[dict(model=m,split=s,task=t,queries=len(rows),ndcg=np.mean([r["ndcg"] for r in rows]),precision=np.mean([r["precision"] for r in rows])) for m,s,t in sorted({(r["model"],r["split"],r["task"]) for r in metrics}) if (rows:=[r for r in metrics if (r["model"],r["split"],r["task"])==(m,s,t)])])
    (out/"run.json").write_text(json.dumps(dict(gpu=torch.cuda.get_device_name(),selection=selection,selected=max(selection,key=lambda k:selection[k]["validation"]),training_pairs=len(pairs)),indent=2))
    print(out,flush=True)
    return selection
