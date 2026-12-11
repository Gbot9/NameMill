# r/software (also works, shortened, for r/Windows11, r/DataHoarder, r/photography)

**Title:** `{{NAME}} – portable bulk renamer with live preview and one-click undo (open source, no installer)`

**Body:**

I got tired of renaming 800 photos by hand, and of bulk renamers that make you tick 40 checkboxes
before you can trust them. So I built the small version: one screen, 7 MB, no installer, MIT.

What it does:

- Find/replace (substring by default, regex if you want it), prefix/suffix, numbering
  (start/step/padding), case rules, spaces → underscores, extension changes, append file date
- Every row shows `current → new` as you type — collisions are red, illegal names amber,
  **before** anything is touched
- Apply writes an undo log first; **Undo last** puts every name back
- CLI: `{{NAME}}.exe --cli rename "D:\Photos" --find IMG_ --replace holiday- --apply --yes`

Measured on my laptop: preview 2,000 files in 0.24 s; apply in 3.1 s (~640 files/s, two renames
per file by design).

Honest limits: files only (no folder renames), no EXIF capture-date token yet, unsigned exe so
SmartScreen warns once.

Repo + source: {{REPO_URL}}
Direct exe: {{DOWNLOAD_URL}} ({{SIZE_MB}} MB)

If it chokes on a folder, tell me the pattern and the folder shape and I will treat it as a bug.

---

**First comment (post yourself):**

Two things I would have wanted to know before writing it:

1. NTFS is case-insensitive, so `report.txt → REPORT.txt` is not a no-op but it also is not a
   plain rename — it needs staging through a temp name, exactly like a swap.
2. The undo log has to be written *before* the batch, not after. Writing it after means a crash
   leaves you with renamed files and no way back.

---

**r/photography variant title:** `Free bulk renamer for photo folders - preview + undo, portable exe`
Body swap-in for that sub: lead with "800 files called `IMG_4821.JPG` → one rule → `2026-07-14_turkey-4821.jpg`"
and mention the mtime caveat (EXIF date token is on the roadmap, mtime works for phone/camera copies).
