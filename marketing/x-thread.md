# X / Mastodon thread

**1/**
800 files called IMG_4821.JPG.
One rule, one live preview, one undo button.
{{NAME}} - 7 MB portable bulk renamer for Windows, no installer, no telemetry.
{{DOWNLOAD_URL}}

**2/**
What it does in one screen:
· find/replace (regex if you want)
· prefix / suffix
· numbering with start · step · padding
· case + spaces → underscores
· extension changes
· append file date

**3/**
The preview is the product.
Every row shows current → new while you type. Two files landing on the same name turn red. Illegal
names turn amber. Nothing is touched until you press Apply.

**4/**
Two-phase renames, because NTFS:
stage to temp name → rename to target. That is what makes a↔b swaps and report.txt→REPORT.txt
case flips work. A naive loop dies on the second half of the pair.

**5/**
Undo is not a feature, it is a promise:
every batch writes a JSON undo log *before* the second phase. One click (or `--cli undo`) puts
every name back.
Measured: 2,000 files previewed in 0.24 s, applied in 3.1 s.

**6/**
Also a CLI, because renaming is a script thing:
`{{EXE_NAME}} --cli rename "D:\Photos" --find IMG_ --replace holiday- --apply --yes`
MIT, source + build script in the repo → {{REPO_URL}}

**Hashtags:** #Windows11 #OpenSource #Python #Productivity
