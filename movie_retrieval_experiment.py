"""Local, reproducible comparison of movie retrieval before and after fine-tuning."""

import csv
import gc
import json
import os
import random
import re
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from safetensors.torch import load_file, save_file
from sentence_transformers import SentenceTransformer


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "experiments"
MODELS = {"e5": "intfloat/multilingual-e5-base", "gemma": "google/embeddinggemma-300m"}
SEED = 42
TOP_K = 5
TRAIN_CAP = 16

# Each intent appears in one split. Two genres means both are required for grade 2.
INTENTS = [
    ("train", "Инээд хүргэх хайр дурлалын кино", "Инээдмийн", "Романтик"),
    ("train", "Гэр бүлээрээ үзэх инээдмийн кино", "Инээдмийн", "Гэр бүлийн"),
    ("train", "Үйл явдал хурдан өрнөх тулаант адал явдал", "Тулаант", "Адал явдалт"),
    ("train", "Шидэт ертөнцөөр аялах фантази адал явдал", "Фантази", "Адал явдалт"),
    ("train", "Айдас төрүүлэх нууцлаг үйл явдалтай кино", "Аймшгийн", "Нууцлаг"),
    ("train", "Дайны үеийн драм үзмээр байна", "Дайнт", "Драм"),
    ("train", "Бодит хүний амьдралыг харуулсан намтарчилсан драм", "Намтар", "Драм"),
    ("train", "Дуу хөгжим голлодог хөгжилтэй инээдмийн кино", "Хөгжмийн", "Инээдмийн"),
    ("train", "Сэтгэл хөдөлгөм романтик драм", "Романтик", "Драм"),
    ("train", "Сансар технологийн шинжлэх ухааны зөгнөлт адал явдал", "Шинжлэх ухааны", "Адал явдалт"),
    ("train", "Хүүхэлдэйн хэлбэртэй инээдмийн кино үзмээр байна", "Хүүхэлдэйн", "Инээдмийн"),
    ("train", "Сэтгэл түгшээсэн нууцлаг триллер", "Нууцлаг", "Триллер"),
    ("validation", "Тулаантай, бас хөгжилтэй инээдмийн кино", "Тулаант", "Инээдмийн"),
    ("validation", "Гэр бүлд зориулсан шидэт ертөнцтэй фантази", "Гэр бүлийн", "Фантази"),
    ("validation", "Технологи болон айдас хосолсон шинжлэх ухааны кино", "Шинжлэх ухааны", "Аймшгийн"),
    ("validation", "Түүхэн цаг үеийг харуулсан адал явдал", "Түүхэн", "Адал явдалт"),
    ("validation", "Хөгжмийн тайз, тоглолтын тухай драм", "Хөгжмийн", "Драм"),
    ("validation", "Гэмт хэргийн тухай сэтгэл хөдөлгөм драм", "Гэмт хэрэг", "Драм"),
    ("test", "Хүүхдэд зориулсан шидэт хүүхэлдэйн кино", "Хүүхэлдэйн", "Фантази"),
    ("test", "Түүхэн хүмүүсийн бодит амьдралын тухай намтар кино", "Түүхэн", "Намтар"),
    ("test", "Нууц хэрэг, гэмт явдалтай кино үзмээр байна", "Гэмт хэрэг", "Нууцлаг"),
    ("test", "Аюул түгшүүртэй, айдас төрүүлэх триллер", "Аймшгийн", "Триллер"),
    ("test", "Шинжлэх ухааны сэдэвтэй цохилт тулаан ихтэй кино", "Шинжлэх ухааны", "Тулаант"),
    ("test", "Спортын тухай сэтгэл хөдөлгөм драм үзмээр байна", "Спортын", "Драм"),
]


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def local_gemma_path(output, revision):
    cache = Path(os.environ.get("HF_HOME", r"D:\downloads\shalgalt\hf_cache"))
    name = "models--google--embeddinggemma-300m"
    local = output / "gemma_base_files"
    for kind in ("hub", "transformers"):
        snapshot = cache / kind / name / "snapshots" / revision
        for source in snapshot.rglob("*"):
            if source.is_file():
                target = local / source.relative_to(snapshot)
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    os.link(source.resolve(), target)
    if not (local / "model.safetensors").exists():
        raise FileNotFoundError("Local EmbeddingGemma weights were not found in the two model caches.")
    return local


def prompts(key, queries, movies):
    if key == "e5":
        return ["query: " + q for q in queries], ["passage: " + m["retrieval_text"] for m in movies]
    return ["task: search result | query: " + q for q in queries], [
        f"title: {m['title']} | text: {m['retrieval_text']}" for m in movies
    ]


def grade_metrics(ranking, grades):
    chosen = ranking[:TOP_K]
    actual = [grades.get(int(p), 0) for p in chosen]
    ideal = sorted(grades.values(), reverse=True)[:TOP_K]
    weights = np.log2(np.arange(2, TOP_K + 2))
    dcg = lambda values: sum((2 ** grade - 1) / weight for grade, weight in zip(values, weights))
    return {
        "ndcg_at_5": float(dcg(actual) / dcg(ideal)),
        "precision_at_5": sum(grade > 0 for grade in actual) / TOP_K,
        "judged_at_5": sum(int(p) in grades for p in chosen) / TOP_K,
    }


def score_rows(method, scores, queries, judgments, eligibility, movies):
    metrics, examples = [], []
    for query, values, grades, allowed in zip(queries, scores, judgments, eligibility, strict=True):
        if not any(grades.values()):
            continue
        ranking = allowed[np.argsort(-values[allowed], kind="stable")]
        identity = {"method": method, "split": query["split"], "query_id": query["id"], "query": query["text"]}
        metrics.append({**identity, **grade_metrics(ranking, grades)})
        for rank, pos in enumerate(ranking[:TOP_K], 1):
            examples.append({**identity, "rank": rank, "movie_id": movies[pos]["movie_id"],
                             "title": movies[pos]["title"], "relevance": grades.get(int(pos), "")})
    return metrics, examples


def encode(model, texts, description):
    print(f"{description} · {len(texts)}", flush=True)
    return model.encode(texts, prompt="", batch_size=8, normalize_embeddings=True,
                        convert_to_numpy=True, show_progress_bar=False)


def trainable_tail(model):
    layer_pattern = re.compile(r"(?:^|\.)(?:layer|layers)\.(\d+)\.")
    matches = [(name, p, layer_pattern.search(name)) for name, p in model.named_parameters()]
    layer_numbers = sorted({int(match[1]) for _, _, match in matches if match})
    if not layer_numbers:
        raise RuntimeError("Could not identify transformer layers.")
    tail = set(layer_numbers[-2:])
    for name, param, match in matches:
        param.requires_grad_(bool((match and int(match[1]) in tail) or re.match(r"^\d+\.linear\.", name)))
    return [param for param in model.parameters() if param.requires_grad]


def train_candidate(model, key, pairs, documents, query_texts, output, validation_score):
    trainable = trainable_tail(model)
    optimizer = torch.optim.AdamW(trainable, lr=1e-5)
    print(f"{key}: {len(pairs)} training pairs, {sum(p.numel() for p in trainable):,} parameters", flush=True)
    model.max_seq_length = 160
    best_metric = -1.0
    for epoch in range(1, 3):
        model.train()
        random.Random(SEED + epoch).shuffle(pairs)
        losses = []
        for start in range(0, len(pairs), 8):
            batch = pairs[start:start + 8]
            texts = [query_texts[q] for q, _, _ in batch] + [documents[p] for _, p, _ in batch]
            features = model.preprocess(texts)
            features = {name: value.to("cuda") if isinstance(value, torch.Tensor) else value
                        for name, value in features.items()}
            target = torch.tensor([grade / 2 for _, _, grade in batch], device="cuda")
            optimizer.zero_grad(set_to_none=True)
            vectors = model(features)["sentence_embedding"]
            left, right = vectors.float().chunk(2)
            loss = torch.nn.functional.mse_loss(torch.nn.functional.cosine_similarity(left, right), target)
            if not torch.isfinite(loss):
                raise RuntimeError(f"Non-finite loss in {key}, epoch {epoch}.")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(trainable, 1.0)
            optimizer.step()
            losses.append(loss.item())
            if len(losses) % 15 == 0:
                print(f"{key} epoch {epoch} batch {len(losses)} loss {np.mean(losses):.4f}", flush=True)
        model.max_seq_length = 512
        metric = validation_score(model)
        model.max_seq_length = 160
        print(f"{key} epoch {epoch}: loss {np.mean(losses):.4f}, validation nDCG@5 {metric:.4f}", flush=True)
        if metric > best_metric:
            output.mkdir(parents=True, exist_ok=True)
            tail = {name: value.detach().cpu().contiguous()
                    for name, value in model.named_parameters() if value.requires_grad}
            save_file(tail, output / "trained_weights.safetensors",
                      metadata={"base_model": MODELS[key], "epoch": str(epoch)})
            del tail
            best_metric = metric


def compare():
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is not available in this notebook kernel.")
    random.seed(SEED)
    torch.manual_seed(SEED)
    unfinished = sorted(
        p for p in DATA.glob("retrieval_benchmark_*")
        if (p / "query_metrics.csv").is_file() and not (p / "run.json").exists()
    )
    output = unfinished[-1] if unfinished else DATA / f"retrieval_benchmark_{time.strftime('%Y%m%d-%H%M%S')}"
    output.mkdir(exist_ok=True)
    stamp = output.name.removeprefix("retrieval_benchmark_")
    print(f"Run output: {output}\nGPU: {torch.cuda.get_device_name(0)}", flush=True)
    with (ROOT / "data" / "processed" / "retrieval_movies.jsonl").open(encoding="utf-8") as stream:
        movies = [json.loads(line) for line in stream]
    movie_positions = {movie["movie_id"]: i for i, movie in enumerate(movies)}
    queries, judgments, eligibility, pairs, label_rows = [], [], [], [], []
    for query_index, (split, query, *required) in enumerate(INTENTS):
        query_id = f"catalog_{query_index + 1:02d}"
        # Exclude unknown genre metadata from this benchmark's candidate pool.
        allowed = np.array([i for i, m in enumerate(movies) if m["genres"]], dtype=int)
        grades = {int(i): len(set(required).intersection(movies[i]["genres"])) for i in allowed}
        if sum(grade == 2 for grade in grades.values()) < 5:
            raise ValueError(f"Fewer than five grade-2 films for {query_id}")
        queries.append({"id": query_id, "split": split, "text": query})
        judgments.append(grades)
        eligibility.append(allowed)
        label_rows.extend({"query_id": query_id, "split": split, "query": query,
                           "movie_id": movies[i]["movie_id"], "relevance": grade,
                           "source": "catalog_genre_rule"} for i, grade in grades.items())
        if split == "train":
            picker = random.Random(SEED + query_index)
            for grade in range(3):
                pool = [i for i, value in grades.items() if value == grade]
                pairs.extend((query_index, i, grade) for i in picker.sample(pool, min(TRAIN_CAP, len(pool))))
    project_labels = defaultdict(list)
    for row in read_csv(DATA / "relevance_labels.csv"):
        if row["relevance"].strip():
            project_labels[row["query_id"]].append(row)
    for query_id, rows in project_labels.items():
        first = rows[0]
        group, age = first["catalog_group"], first["max_age"]
        allowed = np.array([i for i, m in enumerate(movies)
                            if (not group or m["catalog_group"] == group)
                            and (not age or m["age_rating"] is not None and m["age_rating"] <= int(age))], dtype=int)
        queries.append({"id": query_id, "split": "plot_diagnostic", "text": first["query_text"]})
        judgments.append({movie_positions[r["movie_id"]]: int(r["relevance"]) for r in rows})
        eligibility.append(allowed)
    write_csv(output / "catalog_labels.csv", label_rows)
    write_csv(output / "training_pairs.csv", [{"query_id": queries[q]["id"], "query": queries[q]["text"],
              "movie_id": movies[p]["movie_id"], "relevance": grade} for q, p, grade in pairs])
    print(f"Queries: {len(queries)}, catalog judgments: {len(label_rows)}, training pairs: {len(pairs)}", flush=True)
    metrics_path = output / "query_metrics.csv"
    examples_path = output / "examples.csv"
    metrics = read_csv(metrics_path) if metrics_path.exists() else []
    for row in metrics:
        for field in ("ndcg_at_5", "precision_at_5", "judged_at_5"):
            row[field] = float(row[field])
    examples = read_csv(examples_path) if examples_path.exists() else []
    baseline_scores, errors = {}, {}
    validation = [i for i, q in enumerate(queries) if q["split"] == "validation"]

    def record(method, scores):
        new_metrics, new_examples = score_rows(method, scores, queries, judgments, eligibility, movies)
        metrics[:] = [r for r in metrics if r["method"] != method]
        examples[:] = [r for r in examples if r["method"] != method]
        metrics.extend(new_metrics)
        examples.extend(new_examples)
        write_csv(output / "query_metrics.csv", metrics)
        write_csv(output / "examples.csv", examples)
        for split in ("validation", "test", "plot_diagnostic"):
            means = [row["ndcg_at_5"] for row in new_metrics if row["split"] == split]
            print(f"{method:18} {split:17} nDCG@5={np.mean(means):.4f} (n={len(means)})", flush=True)

    for key, model_id in MODELS.items():
        model = None
        try:
            score_cache = output / f"{key}_baseline_scores.npy"
            finished = any(row["method"] == key + "_tuned" for row in metrics)
            if score_cache.exists() and finished:
                baseline_scores[key] = np.load(score_cache, allow_pickle=False)
                print(f"{key}: reusing verified notebook results from this run", flush=True)
                continue
            metadata = next(p for p in DATA.glob("embedding_*_metadata.json")
                            if json.loads(p.read_bytes())["model_id"] == model_id)
            local_id = local_gemma_path(output, json.loads(metadata.read_bytes())["revision"]) if key == "gemma" else model_id
            print(f"{key}: loading base model", flush=True)
            model = SentenceTransformer(str(local_id), device="cuda", local_files_only=True,
                                        model_kwargs={"dtype": torch.float32, "attn_implementation": "eager",
                                                      "low_cpu_mem_usage": True})
            model.max_seq_length = 512
            model.default_prompt_name = None
            query_texts, documents = prompts(key, [q["text"] for q in queries], movies)
            cache_id = metadata.name.removeprefix("embedding_").removesuffix("_metadata.json")
            with np.load(DATA / f"embeddings_{cache_id}.npz", allow_pickle=False) as cache:
                assert cache["movie_ids"].tolist() == list(movie_positions)
                baseline_docs = cache["embeddings"]
            baseline_scores[key] = encode(model, query_texts, key + " baseline queries") @ baseline_docs.T
            np.save(score_cache, baseline_scores[key], allow_pickle=False)
            record(key + "_base", baseline_scores[key])
            if finished:
                continue

            def validation_score(candidate):
                docs = encode(candidate, documents, key + " validation corpus")
                vector = encode(candidate, [query_texts[i] for i in validation], key + " validation queries")
                scores = vector @ docs.T
                results = [
                    grade_metrics(eligibility[i][np.argsort(-values[eligibility[i]], kind="stable")], judgments[i])
                    for i, values in zip(validation, scores, strict=True)
                ]
                return float(np.mean([row["ndcg_at_5"] for row in results]))

            model_dir = ROOT / "models" / f"retrieval_{stamp}_{key}"
            train_candidate(model, key, list(pairs), documents, query_texts, model_dir, validation_score)
            weights = load_file(model_dir / "trained_weights.safetensors")
            assert set(weights) == {name for name, value in model.named_parameters() if value.requires_grad}
            model.load_state_dict(weights, strict=False)
            del weights
            model.max_seq_length = 512
            docs = encode(model, documents, key + " final corpus")
            record(key + "_tuned", encode(model, query_texts, key + " final queries") @ docs.T)
        except Exception as error:
            errors[key] = f"{type(error).__name__}: {error}"
            print(f"{key}: {errors[key]}", flush=True)
        finally:
            del model
            gc.collect()
            torch.cuda.empty_cache()
    if len(baseline_scores) == 2:
        fused = np.zeros_like(next(iter(baseline_scores.values())))
        for scores in baseline_scores.values():
            ranks = np.argsort(np.argsort(-scores, axis=1, kind="stable"), axis=1, kind="stable")
            fused += 1 / (61 + ranks)
        record("rrf_base", fused)
    if not metrics:
        raise RuntimeError(f"No model completed: {errors}")
    groups = defaultdict(list)
    for row in metrics:
        groups[(row["method"], row["split"])].append(row)
    summary = [
        {"method": method, "split": split, "queries": len(rows),
         **{name: float(np.mean([r[name] for r in rows]))
            for name in ("ndcg_at_5", "precision_at_5", "judged_at_5")}}
        for (method, split), rows in sorted(groups.items())
    ]
    ranked = sorted([r for r in summary if r["split"] == "validation"], key=lambda r: -r["ndcg_at_5"])
    winner = ranked[0]["method"]
    write_csv(output / "summary.csv", summary)
    (output / "run.json").write_text(json.dumps({
        "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__, "seed": SEED,
        "catalog_queries": len(INTENTS), "training_pairs": len(pairs),
        "selected_on_catalog_validation": winner, "errors": errors,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Selected on catalog validation: {winner}\nResults: {output}", flush=True)
    return summary, output


def review_plot_results(output):
    """Recalculate diagnostics after grading newly retrieved top-five results."""
    output = Path(output)
    grades = defaultdict(dict)
    for path in (DATA / "relevance_labels.csv", output / "plot_labels_additional.csv"):
        for row in read_csv(path):
            if row["relevance"].strip():
                value = int(row["relevance"])
                assert value in {0, 1, 2}
                seen = grades[row["query_id"]].setdefault(row["movie_id"], value)
                assert seen == value
    rankings = defaultdict(list)
    for row in read_csv(output / "examples.csv"):
        if row["split"] == "plot_diagnostic":
            rankings[(row["method"], row["query_id"])].append(row)
    details = []
    for (method, query_id), rows in sorted(rankings.items()):
        query_grades = grades[query_id]
        indexed = {movie_id: index for index, movie_id in enumerate(query_grades)}
        ranked = [indexed[r["movie_id"]] for r in sorted(rows, key=lambda r: int(r["rank"]))]
        result = grade_metrics(ranked, {indexed[m]: g for m, g in query_grades.items()})
        details.append({"method": method, "query_id": query_id, **result})
    write_csv(output / "reviewed_plot_query_metrics.csv", details)
    grouped = defaultdict(list)
    for row in details:
        grouped[row["method"]].append(row)
    result = [
        {"method": method, "queries": len(rows),
         **{field: float(np.mean([r[field] for r in rows]))
            for field in ("ndcg_at_5", "precision_at_5", "judged_at_5")}}
        for method, rows in grouped.items()
    ]
    write_csv(output / "reviewed_plot_summary.csv", result)
    for row in result:
        print(row)
    return result
