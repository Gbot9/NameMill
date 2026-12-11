"""Engine + CLI tests. Run: python tests/test_namemill.py"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from namemill.fsops import apply as fs_apply, undo as fs_undo          # noqa: E402
from namemill.transform import Rules, new_name, plan, summarise, validate  # noqa: E402

ok = fail = 0


def check(name, fn):
    global ok, fail
    try:
        fn()
        ok += 1
        print(f"[ok]   {name}")
    except Exception as e:  # noqa: BLE001
        fail += 1
        print(f"[FAIL] {name}: {e!r}")


def test_replace():
    r = Rules(find="IMG_", replace="holiday-")
    assert new_name("IMG_4821.JPG", r) == "holiday-4821.JPG"
    r2 = Rules(find="img_", replace="x", match_case=True)
    assert new_name("IMG_1.JPG", r2) == "IMG_1.JPG"
    r3 = Rules(find=r"(\d+)", replace=r"n\1", use_regex=True)
    assert new_name("photo 42.jpg", r3) == "photo n42.jpg"
    r4 = Rules(find="a.b", replace="z")
    got = new_name("xa.bya.bx.txt", r4)
    assert "a.b" not in got and got.endswith(".txt") and "z" in got, got
    print("       regex/substring replace ok")


def test_numbering():
    r = Rules(number=True, number_start=10, number_step=5, number_pad=4, number_sep="-")
    assert new_name("a.txt", r, index=0) == "a-0010.txt"
    assert new_name("a.txt", r, index=2) == "a-0020.txt"


def test_prefix_case_ext():
    r = Rules(prefix="2024_", suffix="-final", case_mode="lower", ext_mode="upper")
    assert new_name("Report.PDF", r) == "2024_report-final.PDF"
    r2 = Rules(case_mode="title", spaces="underscore")
    assert new_name("my holiday photo.jpg", r2) == "My_Holiday_Photo.jpg"
    r3 = Rules(ext_mode="change", ext="jpeg")
    assert new_name("pic.png", r3) == "pic.jpeg"
    r4 = Rules(ext_mode="strip")
    assert new_name("archive.tar.gz", r4) == "archive.tar"


def test_validate():
    assert validate("ok name.txt") == ""
    assert "invalid" not in validate("ok name.txt")
    assert validate("bad:name.txt")
    assert validate("trailing .") != ""
    assert validate("CON.txt") != ""
    assert validate("") != ""


def test_plan_collisions(tmpd=None):
    tmp = Path(tempfile.mkdtemp())
    for n in ("a1.txt", "a2.txt", "keep.txt"):
        (tmp / n).write_text("x")
    files = [str(tmp / "a1.txt"), str(tmp / "a2.txt"), str(tmp / "keep.txt")]
    # a1/a2 both collapse to "x-.txt" -> must be flagged, not silently overwritten
    ch = plan(files, Rules(find=r"a\d", replace="", use_regex=True, prefix="x-"))
    st = summarise(ch)
    assert st["collision"] == 2, st  # both rows of the clashing pair are unsafe
    # target that already exists on disk must be flagged
    ch2 = plan([str(tmp / "a1.txt")], Rules(find="a1", replace="keep"))
    assert ch2[0].status == "collision", ch2[0]
    print(f"       {st}")


def test_apply_and_undo():
    tmp = Path(tempfile.mkdtemp())
    names = ["IMG_001.JPG", "IMG_002.JPG", "IMG_003.JPG"]
    for n in names:
        (tmp / n).write_text(n)
    files = [str(tmp / n) for n in names]
    ch = plan(files, Rules(find="IMG_", replace="holiday-", ext_mode="lower"))
    res = fs_apply(ch, str(tmp / "undo.json"))
    assert res["renamed"] == 3, res
    got = sorted(p.name for p in tmp.iterdir() if p.suffix.lower() == ".jpg")
    assert got == ["holiday-001.jpg", "holiday-002.jpg", "holiday-003.jpg"], got
    back = fs_undo(str(tmp / "undo.json"))
    assert back["restored"] == 3, back
    again = sorted(p.name for p in tmp.iterdir() if p.suffix.lower() == ".jpg")
    assert again == names, again
    print("       apply + undo round-trip ok")


def test_case_only_swap():
    """NTFS is case-insensitive: 'report.txt' -> 'REPORT.txt' must work, and undo must too."""
    tmp = Path(tempfile.mkdtemp())
    (tmp / "report.txt").write_text("a")
    files = [str(tmp / "report.txt")]
    ch = plan(files, Rules(case_mode="upper"))
    res = fs_apply(ch, str(tmp / "u.json"))
    assert res["renamed"] == 1, res
    names = [p.name for p in tmp.iterdir() if p.suffix.lower() == ".txt"]
    assert names == ["REPORT.txt"], names
    back = fs_undo(str(tmp / "u.json"))
    assert back["restored"] == 1, back
    names2 = [p.name for p in tmp.iterdir() if p.suffix.lower() == ".txt"]
    assert names2 == ["report.txt"], names2


def _run(args, **kw):
    return subprocess.run([sys.executable, str(ROOT / "app.py"), *args],
                          capture_output=True, text=True, timeout=120, **kw)


def test_cli_plan_only():
    tmp = Path(tempfile.mkdtemp())
    for n in ("IMG_1.JPG", "IMG_2.JPG"):
        (tmp / n).write_text("x")
    out = tmp / "plan.json"
    p = _run(["--cli", "rename", str(tmp), "--find", "IMG_", "--replace", "p-",
              "--json", str(out), "--quiet"])
    assert p.returncode == 0, p.stderr
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["stats"]["ok"] == 2, data["stats"]
    assert sorted(x.name for x in tmp.glob("*.JPG")) == ["IMG_1.JPG", "IMG_2.JPG"], "dry run modified files"


def test_cli_apply_and_undo():
    tmp = Path(tempfile.mkdtemp())
    for n in ("a 1.txt", "a 2.txt"):
        (tmp / n).write_text("x")
    p = _run(["--cli", "rename", str(tmp), "--spaces", "dash", "--case", "upper",
              "--apply", "--yes", "--undo-dir", str(tmp), "--quiet"])
    assert p.returncode == 0, p.stderr
    names = sorted(x.name for x in tmp.iterdir() if x.suffix == ".txt")
    assert names == ["A-1.txt", "A-2.txt"], names
    undo = sorted(tmp.glob("undo-*.json"))
    assert undo, "no undo log written"
    p2 = _run(["--cli", "undo", str(undo[0])])
    assert p2.returncode == 0, p2.stderr
    names2 = sorted(x.name for x in tmp.iterdir() if x.suffix == ".txt")
    assert names2 == ["a 1.txt", "a 2.txt"], names2
    print("       cli apply + cli undo ok")


def test_cli_no_rules():
    tmp = Path(tempfile.mkdtemp())
    (tmp / "x.txt").write_text("x")
    p = _run(["--cli", "rename", str(tmp)])
    assert p.returncode == 2, p.returncode


if __name__ == "__main__":
    check("find/replace (substring, case, regex)", test_replace)
    check("numbering", test_numbering)
    check("prefix/suffix/case/extension", test_prefix_case_ext)
    check("name validation", test_validate)
    check("collision detection", test_plan_collisions)
    check("apply + undo", test_apply_and_undo)
    check("case-only rename + undo", test_case_only_swap)
    check("cli plan only (no writes)", test_cli_plan_only)
    check("cli apply + cli undo", test_cli_apply_and_undo)
    check("cli without rules exits 2", test_cli_no_rules)
    print(f"\n{ok} passed, {fail} failed")
    sys.exit(1 if fail else 0)
