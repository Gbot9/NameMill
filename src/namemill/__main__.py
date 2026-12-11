"""Argument routing: GUI by default, CLI when --cli is present."""
from __future__ import annotations

import os
import sys

from . import APP_NAME, TAGLINE, __version__


def _hide_console() -> None:
    """The exe is a console-subsystem binary (so CLI callers get real exit codes);
    the GUI hides the console window it inherits."""
    if os.name != "nt":
        return
    try:
        import ctypes
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 0)  # SW_HIDE
    except Exception:
        pass


HELP = f"""{APP_NAME} {__version__} - {TAGLINE}

Usage:
  namemill.exe                        open the GUI
  namemill.exe "D:\\Photos"            open the GUI on a folder
  namemill.exe --demo                 GUI demo (screenshots, no disk writes)
  namemill.exe --cli rename PATH [options]     headless plan/apply
  namemill.exe --cli undo [FILE]               revert the newest (or given) undo log

CLI options (after --cli rename PATH):
  --find TEXT --replace TEXT    substring replace (add --regex for regex)
  --prefix / --suffix TEXT      wrap the stem
  --number --start N --step N --pad N --sep S
  --case none|lower|upper|title
  --spaces keep|underscore|dash|strip
  --ext-mode keep|lower|upper|change|strip --ext .jpg
  --date                        append yyyy-mm-dd from file mtime
  --recursive --only .jpg,.png
  --apply --yes --json FILE --top N --quiet

Exit codes: 0 ok, 1 error, 2 usage.
"""


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    if "--version" in args or "-V" in args:
        print(f"{APP_NAME} {__version__}")
        return 0
    if "--help" in args or "-h" in args:
        print(HELP)
        return 0
    if "--cli" in args:
        args.remove("--cli")
        from .cli import main as cli_main
        if not args:
            print(HELP)
            return 2
        return cli_main(args)

    path, demo = None, False
    rest = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--demo":
            demo = True
        elif a.startswith("--path="):
            path = a.split("=", 1)[1]
        elif a == "--path" and i + 1 < len(args):
            path = args[i + 1]
            i += 1
        else:
            rest.append(a)
        i += 1
    if path is None and rest:
        path = rest[0]

    _hide_console()
    from .gui import run
    return run(initial_path=path, demo=demo)


if __name__ == "__main__":
    sys.exit(main())
