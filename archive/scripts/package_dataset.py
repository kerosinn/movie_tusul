"""Package the notebook and attributed data, excluding environments and model weights."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[2]
files = [ROOT / "movie_project.ipynb", ROOT / "README.mn.md"]
files.extend(path for path in ROOT.glob("*.md") if path not in files)
files.extend(ROOT.glob("requirements*.txt"))
files.extend(ROOT.glob("*.ps1"))
files.extend(path for path in (ROOT / "archive").rglob("*")
             if path.suffix in {".py", ".md", ".ipynb"})
files.extend(path for path in (ROOT / "data/processed").rglob("*") if path.is_file())
files.extend(path for path in (ROOT / "data/experiments").glob("*")
             if path.suffix in {".csv", ".json"})
files.append(ROOT / "data/requests.jsonl")
files.append(ROOT / "output/Hybrid_movie_recommendation_training.pptx")
files.extend((ROOT / "data/reference").glob("movielens_*"))
files.extend((ROOT / "data/reference").glob("*.json"))
files = sorted(set(path for path in files if path.is_file()))
manifest = [{"path": path.relative_to(ROOT).as_posix(),
             "bytes": path.stat().st_size,
             "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            for path in files]
manifest_path = ROOT / "data/manifest.json"
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
destination = ROOT / "mongolian_movie_dataset.zip"
temporary = destination.with_suffix(".zip.tmp")
with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as package:
    for path in files + [manifest_path]:
        package.write(path, path.relative_to(ROOT).as_posix())
with zipfile.ZipFile(temporary) as package:
    assert package.testzip() is None
temporary.replace(destination)
print("Created", destination)
print("Files", len(files) + 1, "bytes", destination.stat().st_size)
