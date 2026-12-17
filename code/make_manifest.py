from pathlib import Path
import csv, hashlib

ROOT = Path(__file__).resolve().parents[1]
manifest = ROOT / "MANIFEST.csv"
rows = []
for p in sorted(ROOT.rglob("*")):
    if not p.is_file() or p == manifest:
        continue
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    rows.append((p.relative_to(ROOT).as_posix(), p.stat().st_size, h.hexdigest()))
with manifest.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(("path", "size_bytes", "sha256"))
    w.writerows(rows)
print(f"Wrote {len(rows)} file records to {manifest.name}")
