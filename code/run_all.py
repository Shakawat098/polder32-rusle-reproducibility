from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = (
    "run_strict50_watermask.py",
    "run_grid_sensitivity.py",
    "run_temporal_support.py",
)
for name in SCRIPTS:
    print(f"Running {name}...", flush=True)
    subprocess.run([sys.executable, str(ROOT / "code" / name)], cwd=ROOT, check=True)
print("All bundled sensitivity analyses completed.")
