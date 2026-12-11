# Show HN

**Title options (≤80 chars):**

1. `Show HN: NameMill – a 7 MB bulk renamer with live preview and one-click undo`
2. `Show HN: I wanted PowerRename without installing 200 MB of PowerToys`
3. `Show HN: Bulk rename 2,000 files with a preview of every result`

**URL:** {{REPO_URL}}

**Text (first comment):**

Every photo tool, every download folder, every "export" leaves me with files called
`IMG_4821.JPG`, `document (3).pdf`, `final_v2_FINAL.docx`. Explorer's F2 handles one file. The
good bulk renamers are either payware, or PowerRename buried inside a 200 MB PowerToys install,
or BRU with its 100-checkbox dialog.

So: {{NAME}}, a 7 MB portable exe with one screen.

What it does:

- find/replace (with regex + case toggle), prefix/suffix, numbering (start/step/padding),
  case rules, spaces → underscores, extension changes, append file date
- **live preview**: every row shows *current → new*, collisions turn red, illegal names turn
  amber, before a single file is touched
- **one-click undo**: each batch writes a JSON undo log first; `--cli undo` replays it
- CLI for scripts: `{{NAME}}.exe --cli rename "D:\Photos" --find IMG_ --replace holiday- --apply --yes`

Engineering bits that were less obvious than they look:

1. **Two-phase renames.** Stage everything to a temp name, then to the target. Without that,
   `a.txt`↔`b.txt` swaps and `report.txt`→`REPORT.txt` case flips fail on NTFS halfway through —
   and "halfway through" is how rename tools lose files you cared about.
2. **Collision detection is a first-class status, not a warning dialog.** Two files landing on the
   same target are blocked and shown red; nothing silently overwrites.
3. **Undo log is written before the second phase**, so even a crash mid-batch is recoverable.

Measured here (i5-10210U, NVMe): preview 2,000 files in 0.24 s (0.12 ms/file); apply 2,000 files
in 3.1 s (~640 files/s) — apply is slow on purpose, it is 4,000 filesystem ops.

Deliberate limits: files only (no folder renames), no EXIF date token yet, no shell extension, no
network code at all. MIT.

Download: {{DOWNLOAD_URL}} (`{{EXE_NAME}}`, {{SIZE_MB}} MB, unsigned - SHA256 in the release)

Happy to talk about the two-phase executor, NTFS case-insensitivity, or why "just use regex" is
the wrong default for a GUI.

---

**Prep answers:**

- *Why not PowerRename?* It is excellent and it is inside PowerToys. Some machines cannot install
  PowerToys (locked-down work laptops), some people do not want a 200 MB dependency for one action.
- *Why is apply slower than preview?* Two renames per file plus an undo-log write. Disk-bound.
- *Does it rename folders?* No. Deliberate: folder renames invalidate every path in the batch.
- *Regex by default?* No - substring, case-insensitive, because that is what 90% of people mean.
