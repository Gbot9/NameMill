<div align="center">

<img src="docs/icon.png" width="96" alt="NameMill icon">

# NameMill

**Rename thousands of files in seconds. Preview every result, undo in one click.**

[![Download](https://img.shields.io/badge/download-NameMill.exe-b45309?style=for-the-badge&logo=windows&logoColor=white)](../../releases/latest)
[![Version](https://img.shields.io/badge/version-1.0.0-blue)](../../releases)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011%20x64-lightgrey)](#requirements)
[![No telemetry](https://img.shields.io/badge/telemetry-none-success)](#privacy)

A 7 MB portable bulk renamer. Find/replace, regex, numbering, case, extensions, file dates -
with a live preview of every single filename and a **one-click undo** for the whole batch.
No installer, no account, no telemetry.

<img src="docs/screenshot.png" alt="NameMill screenshot: rename rules on top, live preview of current vs new name" width="880">

</div>

---

## Why

Explorer's F2 is fine for one file. For 800 holiday photos called `IMG_4821.JPG`, you need a
tool - and the good ones are either payware, 15 years old, or want to install a shell extension.

NameMill is one screen and one idea: **the preview is the product.** You type a rule, every row
updates instantly, collisions are flagged in red before anything happens, and whatever you do can
be reverted because every batch writes an undo log first.

---

## Install

| Option | How |
|---|---|
| **Portable (recommended)** | Grab `NameMill.exe` from [Releases](../../releases/latest) and run it. |
| **Zip + checksums** | `NameMill-1.0.0-win64.zip` + `SHA256SUMS.txt` in the same release. |
| **From source** | `git clone`, then `.\build.ps1` (Python 3.10+, PyInstaller). |

```powershell
Get-FileHash .\NameMill.exe -Algorithm SHA256   # compare with SHA256SUMS.txt
```

**SmartScreen:** unsigned build, so Windows may show *"Windows protected your PC"* once -
**More info → Run anyway**, or verify the hash first. Signing needs a paid certificate; see
[ROADMAP.md](ROADMAP.md).

### Requirements

Windows 10 1809+ / Windows 11, x64, no admin, no runtimes. Single self-contained exe.

---

## Quick start

1. Run `NameMill.exe`, pick a folder (tick **Subfolders** if you want recursion).
2. Type a rule - e.g. **Find** `IMG_` → **Replace with** `holiday-`, tick **Extension → lower**.
3. Check the preview column. Red = collision (two files would get the same name), amber = invalid
   (illegal character, reserved name, trailing dot).
4. **Apply rename** → the batch runs, undo log written → **Undo last** reverts all of it.

### What the rules do

| Control | Behaviour |
|---|---|
| Find / Replace | substring replace on the **name without extension**; tick **Regex** for patterns, **Match case** to stop case-insensitive matching |
| Prefix / Suffix | wrap the stem, applied after find/replace |
| Numbering | appends `_001`, `_002`… with start / step / padding; index follows the preview order |
| Case | `lower` / `upper` / `title` on the **stem** only |
| Spaces | `underscore`, `dash`, or strip entirely |
| Extension | keep / lower / upper / change to a new one / strip |
| Append file date | injects `yyyy-mm-dd` from the file's modified time |

Extension handling is deliberately separate from case: `--case upper --ext-mode upper` gives
`REPORT.TXT`, `--case upper` alone gives `REPORT.txt`. That is the one piece of vocabulary worth
learning, and it exists because "upper-case my extension" and "upper-case my title" are usually
different wishes.

### CLI

```powershell
# preview only - writes a JSON plan, touches nothing
NameMill.exe --cli rename "D:\Photos" --find IMG_ --replace holiday- --ext-mode lower --json plan.json

# apply, with an undo log you can replay
NameMill.exe --cli rename "D:\Photos" --find IMG_ --replace holiday- --apply --yes

# regex + numbering + recursion, media only
NameMill.exe --cli rename "E:\Shows" --regex --find "S(\d+)E(\d+)" --replace "s$1e$2" ^
    --number --start 1 --pad 2 --recursive --only .mkv,.mp4 --apply --yes

# revert the newest batch (or pass a specific log)
NameMill.exe --cli undo
NameMill.exe --cli undo "%LOCALAPPDATA%\NameMill\undo\undo-20261210-192058.json"
```

Exit codes: `0` ok, `1` error (e.g. path missing), `2` usage/no rules.

---

## Measured performance

On the build machine - i5-10210U (4C/8T), 24 GB RAM, NVMe SSD, Windows 10 19045:

| Operation | Volume | Result |
|---|---:|---:|
| Preview computation (dry run) | 2,000 files | **0.24 s** (0.12 ms/file) |
| Apply rename (two-phase, undo log) | 2,000 files | **3.1 s** (~640 files/s) |
| Test suite | - | 10/10 pass |

Applying is disk-bound: each file is renamed twice (to a temp name, then to its target) so that
swaps and case-only renames work on NTFS. That is 4,000 filesystem operations for a 2,000-file
batch - the price of never losing a file to a half-finished rename.

Reproduce: `python tests\bench.py <folder> <rules>` is not shipped; the numbers above come from
`tests\test_namemill.py` plus the inline benchmark described in [docs/benchmarks.md](docs/benchmarks.md).

---

## Safety model

- **Nothing happens without a preview.** The table you approve is the plan that runs.
- **Undo log first.** Every batch writes `%LOCALAPPDATA%\NameMill\undo\undo-<timestamp>.json`
  *before* the second phase, so a crash mid-batch is still recoverable.
- **Two-phase renames.** `a.txt` ↔ `b.txt` swaps and `REPORT.txt` → `report.txt` case flips work;
  a naive loop fails on the second half of a pair.
- **Collisions are blocked, not resolved.** Two files landing on the same name (or on an existing
  file) are marked red and skipped - NameMill never silently overwrites.
- **No delete, no move.** This tool only renames, in place, always inside the folder you chose.

---

## FAQ

**Does it touch folders or subfolder names?** No - files only. Recursion walks subfolders but
renames the files inside.

**Can it rename by EXIF date taken?** Not yet; `Append file date` uses the filesystem mtime, which
cameras and phones usually set correctly. EXIF date is on the roadmap.

**What about very long paths?** Handles paths over 260 chars via `\\?\` prefixing.

**Is my data uploaded anywhere?** There is no network code in the binary - grep the source for
`socket`, `urllib`, `requests` and you will find none.

**Why not PowerRename / Bulk Rename Utility?** Those are good. PowerRename is buried inside
PowerToys (a 200 MB installer); BRU is powerful but famously dense. This is a 7 MB exe with one
screen and an undo button.

**How are the screenshots made?**`n`n`docs/screenshot.png` is rendered straight from the running window with `PrintWindow` into an offscreen bitmap - it is never a screen capture, so it cannot contain anything but the app itself. Regenerate with `python assets\shot.py --exe --demo`; `tests/test_capture_safety.py` enforces that.`n`n## Privacy

Local only, no telemetry, no update check.

## Contributing

Benchmarks from your own hardware and "it choked on this folder" reports are the most useful
contributions. Tests: `python tests\test_namemill.py`.

## License

MIT - see [LICENSE](LICENSE).
