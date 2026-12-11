# Product Hunt

**Name:** {{NAME}}

**Tagline (60 char):**
`Bulk rename with live preview and one-click undo`

**Topics:** Windows · Productivity · Developer Tools · Open Source

**Description (260 char):**
Rename thousands of files with find/replace, regex, numbering, case and extension rules. Every
result is previewed before it happens, and every batch is undoable. 7 MB portable exe, no installer,
no telemetry, MIT.

**Full description:**

### The problem
`IMG_4821.JPG`. `document (3).pdf`. `final_v2_FINAL.docx`. Every download folder and photo library
fills up with names nobody chose. Explorer renames one file at a time; the powerful tools are
payware, buried in a 200 MB suite, or a 100-checkbox dialog.

### The tool
{{NAME}} is one screen and three steps:

1. Pick a folder
2. Type a rule (find/replace, numbering, case, extension, file date)
3. Check the preview — then Apply

### Why people keep it
- **Live preview.** Every row shows current → new while you type; collisions turn red, illegal
  names amber, before anything changes.
- **One-click undo.** Each batch writes a JSON undo log first. Perfect for "that was not what I
  meant" moments.
- **Two-phase renaming.** Swaps and case-only flips work instead of failing halfway.
- **Scriptable.** `--cli rename ... --json plan.json --apply`, real exit codes.
- **7 MB, portable.** No installer, no shell extension, no network code.

### Numbers
Preview 2,000 files in 0.24 s. Apply 2,000 files in 3.1 s (~640 files/s).

**First comment (maker):**

The design decision I am most attached to: collisions are a *status*, not a dialog. If two files
would end up with the same name, both rows go red and the batch refuses to touch them. Rename
tools that "resolve" conflicts by appending `_2` are how you end up with a folder nobody
understands. Source: {{REPO_URL}}

**Gallery:**
1. `docs/screenshot.png` — rules + live preview
2. Terminal: the three CLI commands
3. Icon on plain background
4. Benchmarks table
5. "Before / after" filename column graphic
