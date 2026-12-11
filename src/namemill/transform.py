"""Pure rename logic: rules in, new filenames out. No filesystem writes here."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

INVALID_CHARS = '<>:"/\\|?*'
RESERVED = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | \
           {f"lpt{i}" for i in range(1, 10)}


@dataclass
class Rules:
    find: str = ""
    replace: str = ""
    use_regex: bool = False
    match_case: bool = False
    prefix: str = ""
    suffix: str = ""
    number: bool = False
    number_start: int = 1
    number_step: int = 1
    number_pad: int = 3
    number_sep: str = "_"
    case_mode: str = "none"          # none | lower | upper | title
    spaces: str = "keep"             # keep | underscore | dash | strip
    ext_mode: str = "keep"           # keep | lower | upper | change | strip
    ext: str = ""
    add_date: bool = False           # inject the file's mtime as yyyy-mm-dd

    def is_noop(self) -> bool:
        return not (self.find or self.prefix or self.suffix or self.number or
                    self.case_mode != "none" or self.spaces != "keep" or
                    self.ext_mode != "keep" or self.add_date)


@dataclass
class Change:
    src: str
    dst: str
    status: str = "ok"               # ok | unchanged | collision | invalid
    reason: str = ""
    index: int = 0
    extra: dict = field(default_factory=dict)

    @property
    def src_name(self) -> str:
        return os.path.basename(self.src)

    @property
    def dst_name(self) -> str:
        return os.path.basename(self.dst)


def _apply_case(text: str, mode: str) -> str:
    if mode == "lower":
        return text.lower()
    if mode == "upper":
        return text.upper()
    if mode == "title":
        return text.title()
    return text


def _apply_spaces(text: str, mode: str) -> str:
    if mode == "underscore":
        return re.sub(r"\s+", "_", text.strip())
    if mode == "dash":
        return re.sub(r"\s+", "-", text.strip())
    if mode == "strip":
        return re.sub(r"\s+", "", text)
    return text


def _normalise_ext(ext: str) -> str:
    ext = ext.strip()
    if not ext:
        return ""
    return ext if ext.startswith(".") else "." + ext


def stem_and_ext(filename: str) -> tuple[str, str]:
    """Split 'a.b.txt' -> ('a.b', '.txt'); dotfiles keep their leading dot in the stem."""
    dot = filename.rfind(".")
    if dot <= 0:
        return filename, ""
    return filename[:dot], filename[dot:]


def new_stem(filename: str, rules: Rules, index: int = 0, mtime: float | None = None) -> str:
    stem, _ext = stem_and_ext(filename)

    if rules.find:
        if rules.use_regex:
            flags = 0 if rules.match_case else re.IGNORECASE
            try:
                stem = re.sub(rules.find, rules.replace, stem, flags=flags)
            except re.error:
                pass  # invalid pattern: leave the name untouched, GUI flags it
        elif rules.match_case:
            stem = stem.replace(rules.find, rules.replace)
        else:
            stem = re.sub(re.escape(rules.find), rules.replace.replace("\\", "\\\\"),
                          stem, flags=re.IGNORECASE)

    if rules.add_date and mtime:
        import time as _t
        stem = f"{stem}{rules.number_sep}{_t.strftime('%Y-%m-%d', _t.localtime(mtime))}"

    if rules.number:
        n = rules.number_start + index * rules.number_step
        stem = f"{stem}{rules.number_sep}{str(n).zfill(max(1, rules.number_pad))}"

    stem = _apply_spaces(stem, rules.spaces)
    stem = _apply_case(stem, rules.case_mode)

    if rules.prefix:
        stem = rules.prefix + stem
    if rules.suffix:
        stem = stem + rules.suffix

    return stem


def new_name(filename: str, rules: Rules, index: int = 0, mtime: float | None = None) -> str:
    stem, ext = stem_and_ext(filename)
    base = new_stem(filename, rules, index, mtime)

    mode = rules.ext_mode
    if mode == "lower":
        ext = ext.lower()
    elif mode == "upper":
        ext = ext.upper()
    elif mode == "change":
        ext = _normalise_ext(rules.ext)
    elif mode == "strip":
        ext = ""

    return base + ext


def validate(name: str) -> str:
    """Return '' when the name is legal on NTFS, else a short reason."""
    if not name:
        return "empty name"
    if any(c in INVALID_CHARS for c in name):
        return "contains <>:\"/\\|?*"
    if name != name.strip() and name.rstrip(" .") != name:
        return "trailing space or dot"
    if name.endswith(".") or name.endswith(" "):
        return "trailing space or dot"
    stem = name.split(".")[0].lower()
    if stem in RESERVED:
        return "reserved device name"
    if len(name) > 255:
        return "longer than 255 chars"
    if name in (".", ".."):
        return "relative path token"
    return ""


def plan(paths: list[str], rules: Rules, mtimes: dict[str, float] | None = None) -> list[Change]:
    """Compute the rename plan; collisions are detected case-insensitively (NTFS)."""
    changes: list[Change] = []
    for i, src in enumerate(paths):
        folder = os.path.dirname(src)
        base = os.path.basename(src)
        mtime = (mtimes or {}).get(src)
        try:
            name = new_name(base, rules, i, mtime)
        except Exception as e:  # noqa: BLE001 - a bad regex must not kill the batch
            changes.append(Change(src, src, "invalid", f"rule error: {e}", i))
            continue
        dst = os.path.join(folder, name)
        errors = 0
        if name == base:
            changes.append(Change(src, dst, "unchanged", "", i))
            continue
        reason = validate(name)
        if reason:
            changes.append(Change(src, dst, "invalid", reason, i))
            continue
        changes.append(Change(src, dst, "ok", "", i))

    # collision detection across the batch + against files already on disk
    seen: dict[str, int] = {}
    for c in changes:
        if c.status != "ok":
            continue
        key = c.dst.lower()
        if key in seen:
            c.status = "collision"
            c.reason = "duplicate of an earlier row"
            other = changes[seen[key]]
            if other.status == "ok":
                other.status = "collision"
                other.reason = "duplicate target name"
        else:
            seen[key] = c.index
        if c.status == "ok" and os.path.exists(c.dst) and os.path.normcase(c.dst) != os.path.normcase(c.src):
            if os.path.normcase(c.dst) not in {os.path.normcase(x.src) for x in changes}:
                c.status = "collision"
                c.reason = "target already exists"

    return changes


def summarise(changes: list[Change]) -> dict[str, int]:
    out = {"ok": 0, "unchanged": 0, "collision": 0, "invalid": 0, "total": len(changes)}
    for c in changes:
        out[c.status] = out.get(c.status, 0) + 1
    return out
