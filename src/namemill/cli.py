"""Headless mode: plan, report, apply, undo.

    namemill --cli rename D:\\Photos --find IMG_ --replace holiday- --number --apply
    namemill --cli rename D:\\Music --case lower --spaces dash --json plan.json
    namemill --cli undo            # newest undo log
    namemill --cli undo <file.json>
"""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .fsops import apply as apply_changes
from .fsops import change_to_dict, default_undo_path, list_undo_files, undo as undo_changes
from .transform import Rules, plan, summarise


def collect(path: str, recursive: bool, exts: tuple[str, ...]) -> list[str]:
    import os
    out = []
    if recursive:
        for root, _dirs, files in os.walk(path):
            for f in files:
                if not exts or os.path.splitext(f)[1].lower() in exts:
                    out.append(os.path.join(root, f))
    else:
        for f in os.listdir(path):
            full = os.path.join(path, f)
            if os.path.isfile(full) and (not exts or os.path.splitext(f)[1].lower() in exts):
                out.append(full)
    out.sort(key=lambda p: os.path.basename(p).lower())
    return out


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="namemill --cli",
                                description="Bulk rename files: preview, apply, undo.")
    p.add_argument("--version", action="version", version=f"NameMill {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("rename", help="plan and optionally apply a rename")
    r.add_argument("path")
    r.add_argument("--find", default="")
    r.add_argument("--replace", default="")
    r.add_argument("--regex", action="store_true", help="treat --find as a regex")
    r.add_argument("--match-case", action="store_true")
    r.add_argument("--prefix", default="")
    r.add_argument("--suffix", default="")
    r.add_argument("--number", action="store_true")
    r.add_argument("--start", type=int, default=1)
    r.add_argument("--step", type=int, default=1)
    r.add_argument("--pad", type=int, default=3)
    r.add_argument("--sep", default="_")
    r.add_argument("--case", choices=["none", "lower", "upper", "title"], default="none")
    r.add_argument("--spaces", choices=["keep", "underscore", "dash", "strip"], default="keep")
    r.add_argument("--ext-mode", choices=["keep", "lower", "upper", "change", "strip"], default="keep")
    r.add_argument("--ext", default="")
    r.add_argument("--date", action="store_true", help="append the file mtime as yyyy-mm-dd")
    r.add_argument("--recursive", action="store_true")
    r.add_argument("--only", default="", help="comma-separated extensions, e.g. .jpg,.png")
    r.add_argument("--apply", action="store_true")
    r.add_argument("--yes", action="store_true")
    r.add_argument("--json", metavar="FILE")
    r.add_argument("--undo-dir", default=None)
    r.add_argument("--top", type=int, default=20)
    r.add_argument("--quiet", action="store_true")

    u = sub.add_parser("undo", help="undo a previous apply")
    u.add_argument("file", nargs="?", default=None)
    u.add_argument("--json", metavar="FILE")
    return p


def _print_plan(changes, top: int) -> None:
    shown = [c for c in changes if c.status != "unchanged"][:top]
    for c in shown:
        mark = {"ok": "+", "collision": "!", "invalid": "x"}.get(c.status, " ")
        print(f"  {mark} {c.src_name[:48]:<48} -> {c.dst_name[:48]:<48} {c.reason}")
    if len([c for c in changes if c.status != "unchanged"]) > top:
        print(f"  … {len([c for c in changes if c.status != 'unchanged']) - top} more rows")


def cmd_rename(a) -> int:
    import os
    if not os.path.isdir(a.path):
        print(f"not a folder: {a.path}")
        return 1
    exts = tuple(sorted({e.strip().lower() if e.strip().startswith(".")
                         else "." + e.strip().lower()
                         for e in a.only.split(",") if e.strip()}))
    try:
        files = collect(a.path, a.recursive, exts)
    except OSError as e:
        print(f"cannot read {a.path}: {e.strerror or e}")
        return 1
    rules = Rules(find=a.find, replace=a.replace, use_regex=a.regex, match_case=a.match_case,
                  prefix=a.prefix, suffix=a.suffix, number=a.number, number_start=a.start,
                  number_step=a.step, number_pad=a.pad, number_sep=a.sep, case_mode=a.case,
                  spaces=a.spaces, ext_mode=a.ext_mode, ext=a.ext, add_date=a.date)
    if rules.is_noop():
        print("no rules given - nothing to do (try --find/--prefix/--number/--case/...)")
        return 2
    mtimes = {}
    for f in files:
        try:
            mtimes[f] = os.stat(f).st_mtime
        except OSError:
            pass
    changes = plan(files, rules)
    stats = summarise(changes)
    if not a.quiet:
        print(f"NameMill {__version__} - {stats['total']} files in {a.path}")
        _print_plan(changes, a.top)
        print(f"\n  ok={stats['ok']}  collisions={stats['collision']}  invalid={stats['invalid']}"
              f"  unchanged={stats['unchanged']}")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"version": __version__, "root": a.path, "stats": stats,
                       "changes": [change_to_dict(c) for c in changes]}, fh, indent=2,
                      ensure_ascii=False)
        print(f"  json -> {a.json}")
    if not a.apply:
        return 0
    if stats["ok"] == 0:
        print("  nothing applicable")
        return 0
    if not a.yes:
        ans = input(f"  rename {stats['ok']} files? [y/N] ").strip().lower()
        if ans not in ("y", "yes"):
            print("  cancelled")
            return 0
    undo_path = default_undo_path() if not a.undo_dir else \
        os.path.join(a.undo_dir, os.path.basename(default_undo_path()))
    result = apply_changes(changes, undo_path)
    print(f"  renamed {result['renamed']} files"
          + (f", {len(result['errors'])} skipped" if result["errors"] else ""))
    for p, e in result["errors"][:5]:
        print(f"    ! {os.path.basename(p)}: {e}")
    if result["undo_path"]:
        print(f"  undo log -> {result['undo_path']}")
    return 0


def cmd_undo(a) -> int:
    target = a.file
    if not target:
        files = list_undo_files()
        if not files:
            print("no undo logs found")
            return 1
        target = files[0]
    result = undo_changes(target)
    print(f"restored {result['restored']} files from {target}")
    for p, e in result["errors"][:5]:
        print(f"  ! {p}: {e}")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"undo_file": target, **result}, fh, indent=2, ensure_ascii=False)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "rename":
        return cmd_rename(args)
    if args.cmd == "undo":
        return cmd_undo(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
