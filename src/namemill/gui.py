"""Tkinter front-end: rules on the left of the flow, live preview, one-click undo."""
from __future__ import annotations

import csv
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import APP_NAME, TAGLINE, __version__
from .fsops import apply as apply_changes
from .fsops import change_to_dict, default_undo_path, list_undo_files, undo as undo_changes
from .transform import Change, Rules, plan, summarise

BG = "#f7f6f3"
CARD = "#ffffff"
INK = "#1c1917"
MUTED = "#78716c"
ACCENT = "#b45309"       # amber-700
ACCENT_HI = "#92400e"
OK = "#15803d"
BAD = "#b91c1c"
WARN = "#a16207"


class NameMillApp(tk.Tk):
    def __init__(self, initial_path: str | None = None, demo: bool = False):
        super().__init__()
        self.title(f"{APP_NAME} {__version__} - {TAGLINE}")
        self.geometry("1180x760")
        self.minsize(980, 620)
        self.configure(bg=BG)

        self.files: list[str] = []
        self.changes: list[Change] = []
        self.folder = ""
        self.undo_path = ""
        self._pending = None

        self._style()
        self._build()
        if demo:
            self._seed_demo()
        elif initial_path:
            self.folder_var.set(initial_path)
            self.load_folder()

    # ------------------------------------------------------------------ ui
    def _style(self) -> None:
        st = ttk.Style(self)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure("TFrame", background=BG)
        st.configure("Card.TFrame", background=CARD)
        st.configure("TLabel", background=BG, foreground=INK, font=("Segoe UI", 9))
        st.configure("Card.TLabel", background=CARD, foreground=INK, font=("Segoe UI", 9))
        st.configure("Dim.TLabel", background=CARD, foreground=MUTED, font=("Segoe UI", 8))
        st.configure("H1.TLabel", background=INK, foreground="#ffffff", font=("Segoe UI Semibold", 15))
        st.configure("Sub.TLabel", background=INK, foreground="#a8a29e", font=("Segoe UI", 9))
        st.configure("Sum.TLabel", background=BG, foreground=INK, font=("Segoe UI Semibold", 10))
        st.configure("TButton", font=("Segoe UI", 9), padding=(10, 4))
        st.configure("Accent.TButton", font=("Segoe UI Semibold", 9), background=ACCENT,
                     foreground="#fff", padding=(14, 6), borderwidth=0)
        st.map("Accent.TButton", background=[("active", ACCENT_HI), ("disabled", "#d6d3d1")])
        st.configure("Treeview", font=("Consolas", 9), rowheight=22, background=CARD,
                     fieldbackground=CARD, borderwidth=0)
        st.configure("Treeview.Heading", font=("Segoe UI Semibold", 9), background="#eeece8",
                     foreground=INK, relief="flat")
        st.configure("TCheckbutton", background=CARD, font=("Segoe UI", 9))
        st.configure("TEntry", padding=3)
        st.configure("TCombobox", padding=3)

    def _build(self) -> None:
        head = tk.Frame(self, bg=INK, height=62)
        head.pack(fill="x")
        head.pack_propagate(False)
        left = tk.Frame(head, bg=INK)
        left.pack(side="left", padx=18, pady=9)
        ttk.Label(left, text=APP_NAME, style="H1.TLabel").pack(anchor="w")
        ttk.Label(left, text=TAGLINE, style="Sub.TLabel").pack(anchor="w")
        ttk.Label(head, text=f"v{__version__}  ·  offline  ·  MIT", style="Sub.TLabel").pack(side="right", padx=18)

        body = ttk.Frame(self, padding=(16, 12, 16, 10))
        body.pack(fill="both", expand=True)

        row = ttk.Frame(body)
        row.pack(fill="x")
        ttk.Label(row, text="Folder").pack(side="left", padx=(0, 8))
        self.folder_var = tk.StringVar()
        e = ttk.Entry(row, textvariable=self.folder_var)
        e.pack(side="left", fill="x", expand=True)
        e.bind("<Return>", lambda _e: self.load_folder())
        ttk.Button(row, text="Browse…", command=self.browse).pack(side="left", padx=6)
        ttk.Button(row, text="Load", style="Accent.TButton", command=self.load_folder).pack(side="left")
        self.recursive = tk.BooleanVar(value=False)
        ttk.Checkbutton(row, text="Subfolders", variable=self.recursive,
                        command=self.load_folder).pack(side="left", padx=(12, 0))

        # ---- rules card
        card = ttk.Frame(body, style="Card.TFrame", padding=(12, 10))
        card.pack(fill="x", pady=(10, 8))
        g = ttk.Frame(card, style="Card.TFrame")
        g.pack(fill="x")

        def field(r, c, label, widget):
            ttk.Label(g, text=label, style="Card.TLabel").grid(row=r, column=c, sticky="w", padx=(0, 6), pady=3)
            widget.grid(row=r, column=c + 1, sticky="w", padx=(0, 18), pady=3)

        self.find = tk.StringVar()
        self.replace = tk.StringVar()
        self.use_regex = tk.BooleanVar(value=False)
        self.match_case = tk.BooleanVar(value=False)
        field(0, 0, "Find", ttk.Entry(g, textvariable=self.find, width=18))
        field(0, 2, "Replace with", ttk.Entry(g, textvariable=self.replace, width=18))
        ttk.Checkbutton(g, text="Regex", variable=self.use_regex).grid(row=0, column=4, sticky="w")
        ttk.Checkbutton(g, text="Match case", variable=self.match_case).grid(row=0, column=5, sticky="w")

        self.prefix = tk.StringVar()
        self.suffix = tk.StringVar()
        field(1, 0, "Prefix", ttk.Entry(g, textvariable=self.prefix, width=18))
        field(1, 2, "Suffix", ttk.Entry(g, textvariable=self.suffix, width=18))

        self.number = tk.BooleanVar(value=False)
        self.start = tk.IntVar(value=1)
        self.step = tk.IntVar(value=1)
        self.pad = tk.IntVar(value=3)
        num = ttk.Frame(g, style="Card.TFrame")
        ttk.Checkbutton(num, text="Numbering", variable=self.number).pack(side="left")
        ttk.Label(num, text="start", style="Dim.TLabel").pack(side="left", padx=(8, 2))
        ttk.Spinbox(num, from_=-999, to=99999, width=6, textvariable=self.start).pack(side="left")
        ttk.Label(num, text="step", style="Dim.TLabel").pack(side="left", padx=(8, 2))
        ttk.Spinbox(num, from_=-99, to=99, width=4, textvariable=self.step).pack(side="left")
        ttk.Label(num, text="pad", style="Dim.TLabel").pack(side="left", padx=(8, 2))
        ttk.Spinbox(num, from_=1, to=8, width=4, textvariable=self.pad).pack(side="left")
        field(2, 0, "Numbering", num)

        self.case_mode = tk.StringVar(value="none")
        self.spaces = tk.StringVar(value="keep")
        self.ext_mode = tk.StringVar(value="keep")
        self.ext = tk.StringVar()
        field(3, 0, "Case", ttk.Combobox(g, textvariable=self.case_mode, width=10, state="readonly",
                                         values=["none", "lower", "upper", "title"]))
        field(3, 2, "Spaces", ttk.Combobox(g, textvariable=self.spaces, width=12, state="readonly",
                                          values=["keep", "underscore", "dash", "strip"]))
        field(3, 4, "Extension", ttk.Combobox(g, textvariable=self.ext_mode, width=10, state="readonly",
                                              values=["keep", "lower", "upper", "change", "strip"]))
        field(4, 0, "New ext", ttk.Entry(g, textvariable=self.ext, width=10))
        self.add_date = tk.BooleanVar(value=False)
        ttk.Checkbutton(g, text="Append file date", variable=self.add_date).grid(row=4, column=2, sticky="w")

        for var in (self.find, self.replace, self.prefix, self.suffix, self.ext,
                    self.case_mode, self.spaces, self.ext_mode, self.number, self.start,
                    self.step, self.pad, self.use_regex, self.match_case, self.add_date):
            var.trace_add("write", lambda *_a: self._schedule_preview())

        # ---- preview
        wrap = ttk.Frame(body, style="Card.TFrame")
        wrap.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(wrap, columns=("src", "dst", "status"), show="headings")
        for key, label, w in (("src", "Current name", 420), ("dst", "New name", 420),
                              ("status", "Status", 120)):
            self.tree.heading(key, text=label)
            self.tree.column(key, width=w, anchor="w", stretch=(key != "status"))
        self.tree.tag_configure("ok", foreground="#1c1917")
        self.tree.tag_configure("unchanged", foreground="#a8a29e")
        self.tree.tag_configure("collision", foreground=BAD)
        self.tree.tag_configure("invalid", foreground=WARN)
        vs = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vs.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vs.pack(side="right", fill="y")

        # ---- footer
        foot = ttk.Frame(body)
        foot.pack(fill="x", pady=(10, 0))
        self.summary = ttk.Label(foot, text="Pick a folder to preview renames.", style="Sum.TLabel")
        self.summary.pack(side="left")
        ttk.Button(foot, text="Export CSV", command=self.export_csv).pack(side="right")
        self.apply_btn = ttk.Button(foot, text="Apply rename", style="Accent.TButton",
                                    command=self.do_apply, state="disabled")
        self.apply_btn.pack(side="right", padx=8)
        self.undo_btn = ttk.Button(foot, text="Undo last", command=self.do_undo)
        self.undo_btn.pack(side="right", padx=(0, 4))
        self.status = ttk.Label(body, text="Find/replace, numbering, case, extensions - the preview updates as you type.",
                                style="TLabel")
        self.status.pack(fill="x", pady=(6, 0))

    # ------------------------------------------------------------- helpers
    def rules(self) -> Rules:
        return Rules(find=self.find.get(), replace=self.replace.get(),
                     use_regex=self.use_regex.get(), match_case=self.match_case.get(),
                     prefix=self.prefix.get(), suffix=self.suffix.get(),
                     number=self.number.get(), number_start=int(self.start.get() or 0),
                     number_step=int(self.step.get() or 1), number_pad=int(self.pad.get() or 1),
                     case_mode=self.case_mode.get(), spaces=self.spaces.get(),
                     ext_mode=self.ext_mode.get(), ext=self.ext.get(),
                     add_date=self.add_date.get())

    def browse(self) -> None:
        p = filedialog.askdirectory(title="Choose a folder")
        if p:
            self.folder_var.set(p)
            self.load_folder()

    def load_folder(self) -> None:
        folder = self.folder_var.get().strip().strip('"')
        if not folder or not os.path.isdir(folder):
            messagebox.showwarning("NameMill", "Pick an existing folder first.")
            return
        self.folder = folder
        files = []
        if self.recursive.get():
            for root, _d, fs in os.walk(folder):
                files += [os.path.join(root, f) for f in fs]
        else:
            files = [os.path.join(folder, f) for f in os.listdir(folder) if os.path.isfile(os.path.join(folder, f))]
        self.files = sorted(files, key=lambda p: os.path.basename(p).lower())
        self.status.configure(text=f"{len(self.files)} files loaded from {folder}")
        self.refresh()

    def _schedule_preview(self) -> None:
        if self._pending:
            self.after_cancel(self._pending)
        self._pending = self.after(250, self.refresh)

    def refresh(self) -> None:
        self._pending = None
        self.tree.delete(*self.tree.get_children())
        if not self.files:
            self.summary.configure(text="No files loaded.")
            self.apply_btn.configure(state="disabled")
            return
        rules = self.rules()
        mtimes = {}
        if rules.add_date:
            for f in self.files:
                try:
                    mtimes[f] = os.stat(f).st_mtime
                except OSError:
                    pass
        self.changes = plan(self.files, rules, mtimes)
        for c in self.changes:
            self.tree.insert("", "end", values=(c.src_name, c.dst_name,
                                                c.status if c.status != "ok" else "will rename"),
                             tags=(c.status,))
        st = summarise(self.changes)
        self.summary.configure(
            text=f"{st['total']} files  ·  {st['ok']} will rename  ·  "
                 f"{st['collision']} collisions  ·  {st['invalid']} invalid  ·  {st['unchanged']} unchanged")
        self.apply_btn.configure(state="normal" if st["ok"] else "disabled")

    # ------------------------------------------------------------- actions
    def do_apply(self) -> None:
        st = summarise(self.changes)
        if not st["ok"]:
            return
        if not messagebox.askyesno("Rename files?", f"Rename {st['ok']} files?\n\n"
                                                   f"An undo log is written first, so 'Undo last' reverts it."):
            return
        self.undo_path = default_undo_path()
        result = apply_changes(self.changes, self.undo_path)
        msg = f"Renamed {result['renamed']} files."
        if result["errors"]:
            msg += f"\n{len(result['errors'])} skipped:\n" + "\n".join(
                f"· {os.path.basename(p)}: {e}" for p, e in result["errors"][:5])
        messagebox.showinfo("NameMill", msg)
        self.load_folder()

    def do_undo(self) -> None:
        candidates = [self.undo_path] if self.undo_path and os.path.exists(self.undo_path) else list_undo_files()
        if not candidates:
            messagebox.showinfo("NameMill", "No undo log found - nothing to revert.")
            return
        target = candidates[0]
        if not messagebox.askyesno("Undo rename?", f"Restore names from\n{os.path.basename(target)}?"):
            return
        result = undo_changes(target)
        messagebox.showinfo("NameMill", f"Restored {result['restored']} files"
                                        + (f"\n{len(result['errors'])} could not be restored" if result["errors"] else ""))
        self.load_folder()

    def export_csv(self) -> None:
        if not self.changes:
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="namemill-plan.csv",
                                           filetypes=[("CSV", "*.csv")])
        if not path:
            return
        with open(path, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["status", "current", "new", "reason"])
            for c in self.changes:
                w.writerow([c.status, c.src_name, c.dst_name, c.reason])
        self.status.configure(text=f"Plan saved to {path}")

    # ---------------------------------------------------------------- demo
    def _seed_demo(self) -> None:
        self.folder_var.set("D:\\Photos\\2024\\Turkey")
        self.folder = self.folder_var.get()
        names = ["IMG_4821.JPG", "IMG_4822.JPG", "IMG_4823.JPG", "IMG_4824.JPG",
                 "IMG_4825.JPG", "IMG_4826.JPG"]
        self.files = [os.path.join(self.folder, n) for n in names]
        self.find.set("IMG_")
        self.replace.set("holiday-")
        self.case_mode.set("lower")
        self.ext_mode.set("lower")
        self.number.set(False)
        self.refresh()
        self.status.configure(text="6 files loaded from D:\\Photos\\2024\\Turkey  ·  preview updates live")


def run(initial_path: str | None = None, demo: bool = False) -> int:
    app = NameMillApp(initial_path=initial_path, demo=demo)
    app.mainloop()
    return 0
