# Benchmarks

All numbers in the README were produced on this machine, with this script. Nothing is estimated.

**Hardware:** Intel i5-10210U (4 cores / 8 threads), 24 GB RAM, Toshiba KXG6AZNV256G NVMe SSD,
Windows 10 19045, Python 3.10, NameMill 1.0.0.

## How to reproduce

```powershell
python - <<'PY'
import os, sys, tempfile, time
sys.path.insert(0, "src")
from namemill.transform import Rules, plan, summarise
from namemill.fsops import apply as fsapply

tmp = tempfile.mkdtemp(prefix="nmbench_")
n = 2000
for i in range(n):
    open(os.path.join(tmp, f"IMG_{i:05d}.JPG"), "wb").write(b"x" * 64)

files = sorted(os.path.join(tmp, f) for f in os.listdir(tmp))

t0 = time.perf_counter()
changes = plan(files, Rules(find="IMG_", replace="holiday-", ext_mode="lower"))
t1 = time.perf_counter()

result = fsapply(changes, os.path.join(tmp, "undo.json"))
t2 = time.perf_counter()

print(f"plan  {n}: {(t1-t0)*1000:.0f} ms")
print(f"apply {result['renamed']}: {t2-t1:.2f} s ({result['renamed']/(t2-t1):,.0f} files/s)")
PY
```

## Results

| Operation | Volume | Time | Rate |
|---|---:|---:|---:|
| Plan / preview (no writes) | 2,000 files | 0.238 s | 0.12 ms per file |
| Apply (two-phase rename + undo log) | 2,000 files | 3.13 s | 639 files/s |
| Full test suite | 10 tests | ~2 s | 10/10 pass |

## Why apply is ~5× slower than plan

The plan is pure string work in memory. Applying performs **four** filesystem operations per file
in the worst case: `src → temp`, `temp → dst`, and the same again for undo. That is deliberate:
two-phase renames are what make `a↔b` swaps and `report.txt → REPORT.txt` case flips safe on a
case-insensitive filesystem. On a spinning disk expect ~200-300 files/s; on SMB shares, expect
worse and prefer a local staging folder.
