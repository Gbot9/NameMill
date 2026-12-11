# Roadmap

Ordered by "number of people who already asked for it", not by how fun it is to build.

## 1.1 - the three obvious gaps
- [ ] Code signing so SmartScreen stops warning
- [ ] EXIF date token (`{exif-date}`, `{exif-time}`) - cameras lie about mtime more often than they should
- [ ] Save/load rule sets (JSON) so a workflow is reusable, not retyped
- [ ] Remember last folder + window size

## 1.2 - power without clutter
- [ ] Rename folders (opt-in, bottom-up so paths stay valid)
- [ ] Move files into `yyyy/mm` subfolders as part of the same batch (still undoable)
- [ ] Collision auto-fix ("append _2 until free") as an explicit choice, never the default
- [ ] Undo browser: list recent batches with file counts and timestamps

## 1.3 - if the first two land
- [ ] Multi-step rule chains with per-step preview
- [ ] Watch mode: apply rules to files dropped into a folder
- [ ] Winget manifest
- [ ] Localisation (the UI is 60 strings)

## Explicitly not planned
- Delete, move-outside-folder, or any destructive default
- Shell extension / context-menu hook (installer-free is the whole point)
- Cloud sync of rule sets, accounts, telemetry, ads
- Silent bulk rename without a preview - in any mode
