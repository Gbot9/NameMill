"""Two-phase rename executor with an undo log (JSON on disk)."""
from __future__ import annotations

import json
import os
import time
from dataclasses import asdict

from .transform import Change


def _tmp_for(path: str, idx: int) -> str:
    d, b = os.path.split(path)
    return os.path.join(d, f".nm{idx:05d}-{b}.tmp")


def apply(changes: list[Change], undo_path: str) -> dict:
    """Rename every change with status 'ok'. Returns {renamed, errors, undo_path}.

    Two phases: everything moves to a temp name first, then to its target. That makes
    swaps (a<->b) and case-only renames (report.txt -> REPORT.txt) work on NTFS, where a
    plain one-phase loop would fail on the second half of the pair.
    """
    todo = [c for c in changes if c.status == "ok" and c.src != c.dst]
    errors: list[tuple[str, str]] = []
    staged: list[tuple[str, str, Change]] = []  # (tmp, dst, change)

    for i, c in enumerate(todo):
        tmp = _tmp_for(c.src, i)
        try:
            os.rename(c.src, tmp)
            staged.append((tmp, c.dst, c))
        except OSError as e:
            errors.append((c.src, f"{e.strerror or e}"))

    done: list[Change] = []
    for tmp, dst, c in staged:
        try:
            os.rename(tmp, dst)
            done.append(c)
        except OSError as e:
            errors.append((c.src, f"{e.strerror or e}"))
            try:
                os.rename(tmp, c.src)  # put it back where we found it
            except OSError:
                errors.append((c.src, "could not restore original name"))

    payload = {
        "tool": "NameMill",
        "version": 1,
        "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "pairs": [[c.dst, c.src] for c in done],  # reversed order for undo
    }
    if done:
        os.makedirs(os.path.dirname(os.path.abspath(undo_path)), exist_ok=True)
        with open(undo_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
    return {"renamed": len(done), "errors": errors,
            "undo_path": undo_path if done else "", "changes": done}


def undo(undo_path: str) -> dict:
    """Reverse a previous apply() run. Returns {restored, errors}."""
    with open(undo_path, "r", encoding="utf-8") as fh:
        payload = json.load(fh)
    pairs = payload.get("pairs", [])
    restored, errors = 0, []
    staged: list[tuple[str, str, str]] = []
    for i, (dst, src) in enumerate(reversed(pairs)):
        if not os.path.exists(dst):
            errors.append((dst, "missing - cannot undo"))
            continue
        tmp = _tmp_for(dst, i)
        try:
            os.rename(dst, tmp)
            staged.append((tmp, src, dst))
        except OSError as e:
            errors.append((dst, str(e)))
    for tmp, src, dst in staged:
        try:
            os.rename(tmp, src)
            restored += 1
        except OSError as e:
            errors.append((dst, str(e)))
            try:
                os.rename(tmp, dst)
            except OSError:
                pass
    return {"restored": restored, "errors": errors}


def default_undo_path() -> str:
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "NameMill", "undo", f"undo-{time.strftime('%Y%m%d-%H%M%S')}.json")


def list_undo_files(folder: str | None = None) -> list[str]:
    folder = folder or os.path.dirname(default_undo_path())
    try:
        files = [os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".json")]
    except OSError:
        return []
    return sorted(files, key=os.path.getmtime, reverse=True)


def change_to_dict(c: Change) -> dict:
    d = asdict(c)
    d["src_name"] = c.src_name
    d["dst_name"] = c.dst_name
    return d
