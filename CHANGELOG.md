# Changelog

All notable changes to this project. Format follows [Keep a Changelog](https://keepachangelog.com);
versions follow [SemVer](https://semver.org).

## [1.0.0] - 2026-12-10

First public release. Windows 10/11 x64, portable single file.

### Added
- GUI (tkinter, stdlib only): folder picker with optional recursion, rule panel
  (find/replace with regex + match case, prefix/suffix, numbering with start/step/padding,
  case, spaces, extension mode, append file date), live preview table with per-row status.
- CLI (`--cli rename` / `--cli undo`): `--json` plan export, `--apply` with confirmation,
  `--recursive`, `--only .jpg,.png`, full rule flag set, `--quiet`.
- Two-phase rename executor: temp-name staging so swaps and case-only renames work on NTFS,
  0o-safe error handling, per-file error reporting.
- Undo: every applied batch writes `%LOCALAPPDATA%\NameMill\undo\undo-<timestamp>.json`;
  `--cli undo` and the GUI's **Undo last** replay it.
- Collision detection across the batch and against files already on disk; invalid names
  (reserved device names, illegal characters, trailing dots) blocked before execution.
- Packaging: PyInstaller onefile build (6.7 MB), embedded icon and version resource,
  `SHA256SUMS.txt`, portable zip.
- 10 automated tests covering rules, validation, collisions, apply/undo round-trip,
  case-only renames, and CLI dry-run/apply/undo.

### Known limitations
- Not code-signed: SmartScreen requires "More info → Run anyway" on first run.
- Files only - folders and subfolder names are never renamed.
- Date tokens come from filesystem mtime, not EXIF capture date (see [ROADMAP.md](ROADMAP.md)).
- Case rules apply to the stem; the extension has its own explicit control.

[1.0.0]: ../../releases/tag/v1.0.0
