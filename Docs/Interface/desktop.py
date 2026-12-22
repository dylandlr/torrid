"""Desktop reading and writing desk for Story Agent 3. Run with Python 3.11."""

import json
from math import cos, pi, sin
from pathlib import Path
from queue import Empty, Queue
import re
import threading
import tkinter as tk
from tkinter import filedialog, font as tkfont, messagebox, ttk
import time

import engine
import ledger


HERE = Path(__file__).resolve().parent
# Mirror the Vey tokens in Torrid UI/base.css locally so this folder runs on its own.
NAVY, ENAMEL, WELL, EDGE = "#101C26", "#172B37", "#09141E", "#385460"
BRASS, IVORY, PATINA, MIST = "#DFB971", "#F0E6CF", "#79D9CF", "#ADBEC1"
PAPER, INK, OXBLOOD, TEAL = "#F1E9D6", "#18272C", "#88382E", "#205D58"
RULE, QUIET, RED = "#C4B593", "#4C5957", "#FFAB97"
UI = ("Segoe UI", 10)
BOLD = ("Segoe UI", 10, "bold")
SMALL = ("Segoe UI", 9)
CAP = ("Segoe UI", 9, "bold")
SERIF = ("Georgia", 13)
RAIL = 275
VIEWS = ("Manuscript", "World bible", "Reviews")
TOPICS = ("Premise & facts", "Characters & knowledge", "Items & owners",
          "Factions & relations", "Routes & travel times")
EXAMPLE = ("At the ferry office, a clerk finds her dead brother’s signature on "
           "today’s passenger list. The ink is still wet.")


def clock(minute):
    if type(minute) is not int or minute < 0:
        return "Time unknown"
    day, rest = divmod(minute, 1440)
    return f"Day {day + 1}   ·   {rest // 60:02}:{rest % 60:02}"


def manuscript(snapshot):
    parts = [snapshot["name"]]
    for n, scene in enumerate(snapshot["scenes"], 1):
        parts.append(f'{n}. {scene["title"]}\n\n{scene["text"]}')
    return "\n\n\n".join(parts) + "\n"


def world_history(scenes, opening=None):
    """Index only the accepted scene sequence supplied by Store.read."""
    sources, changes = {}, {}
    if opening:
        for person, entry in opening["characters"].items():
            for fact in entry["knows"]:
                sources[(person, fact)] = "Opening knowledge"
        for rel in opening["relations"]:
            pair = frozenset((rel["a"], rel["b"]))
            changes[pair] = [("Opening stance", rel["stance"], rel["reason"])]
    for number, scene in enumerate(scenes, 1):
        for event in scene["events"]:
            op = event["op"]
            if op not in ("witness", "tell", "relation"):
                continue
            who, what, to, why = (event[key] for key in ("who", "what", "to", "why"))
            when = f'Scene {number:02}   ·   {clock(event["minute"])}'
            if op == "relation":
                pair = frozenset((who, to))
                changes.setdefault(pair, []).append((when, what, why))
            elif op == "witness":
                sources.setdefault((who, what), f"{when}   ·   Witnessed   ·   {why}")
            else:
                # Telling requires prior knowledge, even if the speaker later hears it again.
                sources.setdefault((who, what), "Opening knowledge")
                channel = f"   ·   {why}" if why else ""
                sources.setdefault((to, what), f"{when}   ·   Told by {who}{channel}")
    return sources, changes


def check_evidence(review):
    """Some editors append a proposed event list to their prose note."""
    note = str(review.get("note") or "")
    proposed = review.get("proposed_events")
    if note.lstrip().startswith("{"):
        try:
            parts = json.loads(note)
            if isinstance(parts.get("check"), str) and isinstance(parts.get("events"), list):
                return parts["check"], parts["events"]
        except (ValueError, RecursionError):
            pass
    match = re.search(r"\n+(?:[^\n]{0,50}ledger\s*:?\s*)?(\[\s*\{.*\}\s*\])\s*$", note, re.S | re.I)
    if match and proposed is None:
        try:
            events = json.loads(match.group(1))
        except (ValueError, RecursionError):
            pass
        else:
            if all(isinstance(event, dict) and "op" in event for event in events):
                return note[:match.start()].rstrip(), events
    return note, proposed


def frame(parent, bg=None, **options):
    return tk.Frame(parent, bg=bg or parent["bg"], **options)


def caps(text):
    return "\u2009".join(text.upper())


def label(parent, text="", font=UI, color=IVORY, **options):
    return tk.Label(parent, text=text, font=font, fg=color, bg=parent["bg"],
                    anchor="w", justify="left", bd=0, padx=0, pady=0, **options)


def button(parent, text, command, mode="secondary", **options):
    bg, fg, hover, edge = {
        "secondary": ("#233E4C", IVORY, "#2F5561", EDGE),
        "primary": (PATINA, WELL, "#A6F0E6", PATINA),
        "brass": (BRASS, WELL, "#F5D495", BRASS),
        "ghost": (parent["bg"], IVORY, "#243E4B", parent["bg"]),
        "paper": ("#E3D8BF", INK, "#D5C6A7", RULE),
    }[mode]
    btn = tk.Button(parent, text=text, command=command, font=BOLD,
                    fg=fg, bg=bg, activeforeground=fg, activebackground=hover,
                    disabledforeground="#859DA4" if fg == IVORY else "#5E584D",
                    highlightthickness=1, highlightbackground=edge,
                    highlightcolor=OXBLOOD if mode == "paper" else IVORY, bd=0, relief="flat",
                    cursor="hand2", padx=12, pady=5, takefocus=True, **options)
    # Win32 only applies activebackground while the mouse button is down.
    btn.bind("<Enter>", lambda e: btn.configure(bg=hover) if btn["state"] != "disabled" else None)
    btn.bind("<Leave>", lambda e: btn.configure(bg=bg))
    btn.bind("<Return>", lambda e: (btn.invoke(), "break")[1])
    return btn


def editor(parent, paper=False, **options):
    bg, fg = (PAPER, INK) if paper else (WELL, IVORY)
    box = tk.Text(parent, bg=bg, fg=fg, font=SERIF, wrap="word", width=1,
                  padx=12, pady=9, spacing2=4, spacing3=3, bd=0, undo=True,
                  highlightthickness=1, highlightbackground=RULE if paper else EDGE,
                  highlightcolor=OXBLOOD if paper else PATINA,
                  insertbackground=fg, selectbackground=TEAL, selectforeground="white",
                  **options)
    box.bind("<Tab>", lambda e: (box.tk_focusNext().focus_set(), "break")[1])
    box.bind("<Shift-Tab>", lambda e: (box.tk_focusPrev().focus_set(), "break")[1])
    box.bind("<Control-a>", lambda e: (box.tag_add("sel", "1.0", "end-1c"), "break")[1])
    return box


def replace(box, text):
    box.configure(state="normal")
    box.delete("1.0", "end")
    box.insert("1.0", text)
    box.edit_reset()
    box.yview_moveto(0)


def compass(parent, size):
    """Vey's compass and three water lines, drawn in the mark's 100-unit grid."""
    c = tk.Canvas(parent, bg=parent["bg"], width=size, height=size, highlightthickness=0)
    fine, thick = max(1, round(size * .016)), max(1, round(size * .029))
    for start in (3, 103, 187, 279):
        c.create_arc(10, 10, 90, 90, start=start, extent=74, style="arc", outline=BRASS, width=fine)
    for start in (12, 114):
        c.create_arc(16, 16, 84, 84, start=start, extent=54, style="arc", outline=BRASS, width=thick)
    for segment in ((27, 24, 20, 17), (73, 24, 80, 17), (24, 73, 18, 79), (76, 73, 82, 79),
                    (16, 50, 1, 50), (84, 50, 99, 50), (50, 79, 50, 99)):
        c.create_line(*segment, fill=BRASS, width=fine)
    c.create_polygon(50, 2, 64, 51, 50, 41, 36, 51, fill=BRASS)
    c.create_polygon(50, 10, 50, 39, 59, 45, fill=ENAMEL)
    c.create_polygon(45, 49, 50, 44, 55, 49, 50, 54, fill=BRASS)
    for line in ((17, 54, 28, 52, 50, 62, 72, 52, 83, 54), (22, 63, 29, 62, 50, 71, 71, 62, 78, 63),
                 (32, 74, 50, 82, 68, 74)):
        c.create_line(*line, smooth=True, fill=PATINA, width=thick)
    c.scale("all", 0, 0, size / 100, size / 100)
    return c


def window_icon(root):
    # Deliberately simplify the needle and waves at the Windows title-bar size.
    rows = (
        ".......##.......", "....##.##.##....", "...#...##...#...", "..#....##....#..",
        ".#....####....#.", ".#....####....#.", ".....##..##.....", "###....##....###",
        "...~~~....~~~...", ".#....~~~~....#.", ".#.~~~....~~~.#.", "..#...~~~~...#..",
        "...#.~~~~~~.#...", "....##....##....", "......####......", ".......##.......",
    )
    colors = {".": NAVY, "#": BRASS, "~": PATINA}
    icon = tk.PhotoImage(master=root, width=16, height=16)
    icon.put(tuple(tuple(colors[cell] for cell in row) for row in rows))
    root.iconphoto(True, icon, icon.zoom(2))


def folio(parent, inset):
    """Clip the paper corners and keep the inner rule clear of scrolling text."""
    surround = tk.Canvas(parent, bg=parent["bg"], highlightthickness=0, width=1, height=1)
    surround.pack(fill="both", expand=True)
    page = frame(surround, PAPER)
    page.pack(fill="both", expand=True, padx=inset, pady=inset)

    def redraw(event):
        surround.delete("all")
        w, h = event.width-1, event.height-1
        for d, line, fill in ((0, BRASS, PAPER), (inset//2, RULE, "")):
            k = inset + d//2
            surround.create_polygon(k, d, w-k, d, w-d, k, w-d, h-k, w-k, h-d,
                                    k, h-d, d, h-k, d, k, fill=fill, outline=line)
        for x in (inset*2, w-inset*2):
            for y in (inset//2, h-inset//2):
                surround.create_polygon(x-3, y, x, y-3, x+3, y, x, y+3, fill=OXBLOOD)

    surround.bind("<Configure>", redraw)
    return page


def harbour(parent, scale):
    """Small original engraving of the tram and ferry. Clock text sits in the open sky."""
    c = tk.Canvas(parent, bg=ENAMEL, highlightthickness=0, height=round(132 * scale))
    skyline, far, light = "#254656", "#345968", "#729998"
    c.create_polygon(0, 68, 160, 58, 194, 38, 275, 45, 275, 113, 0, 113, fill=skyline)
    c.create_polygon(0, 75, 113, 60, 177, 66, 275, 51, 275, 111, 0, 111, fill=far)
    c.create_oval(188, 21, 254, 87, outline="#537675")
    c.create_oval(194, 27, 248, 81, fill="#D7AD6A", outline="")
    for y, x, w in ((38, 172, 40), (44, 231, 33), (48, 182, 17), (53, 213, 59),
                    (57, 84, 36), (63, 145, 54), (71, 60, 31)):
        c.create_line(x, y, x+w, y, fill=far)
    # Rooflines, chimneys and tower with a beacon on the far side of the river.
    for x, y, w in ((0, 77, 21), (20, 81, 26), (45, 73, 20), (64, 81, 38),
                    (100, 77, 16), (114, 72, 40), (130, 67, 14), (153, 78, 56),
                    (195, 68, 26), (219, 61, 34), (252, 71, 24)):
        c.create_polygon(x, 102, x, y, x+4, y-4, x+w, y, x+w, 102, fill=skyline)
        for i in range(x+5, x+w-3, 5):
            c.create_line(i, y+4, i, y+7, fill=light)
    c.create_polygon(199, 96, 204, 42, 202, 39, 202, 36, 213, 36, 213, 39, 211, 42, 218, 96,
                     fill=NAVY)
    c.create_polygon(201, 33, 207, 25, 214, 33, fill=NAVY)
    c.create_rectangle(204, 33, 211, 36, fill=IVORY, outline=NAVY)
    c.create_line(207, 27, 207, 17, fill=NAVY)
    c.create_line(211, 42, 214, 71, fill=BRASS)
    for y in (47, 58, 69):
        c.create_line(207, y, 207, y+3, fill=BRASS)
    # The tramway rises toward the right bank.
    for x, y in ((10, 82), (83, 75), (166, 66), (246, 57)):
        c.create_polygon(x-5, 105, x-1, y, x+2, y, x+5, 105, fill=WELL)
        c.create_line(x, y, x, y-16, x+5, y-16, fill=WELL)
        c.create_line(x-12, y, x, y+14, x+11, y-2, fill=WELL, width=2)
        c.create_line(x, y-15, x+36, y-11, x+80, y-24, fill=WELL, smooth=True)
    c.create_line(0, 85, 275, 55, width=max(2, round(3*scale)), fill=WELL)
    c.create_polygon(109, 71, 109, 60, 149, 56, 149, 67, fill=NAVY)
    for i in range(7):
        x = 112+i*5
        c.create_line(x, 62-i*.5, x, 66-i*.5, fill=BRASS, width=2)
    c.create_rectangle(0, 97, 275, 132, outline="", fill=NAVY)
    c.create_line(0, 98, 275, 98, fill=light)
    for i in range(37):
        x, y = (i * 53) % 270, 99 + (i * 7) % 27
        c.create_line(x, y, x + 5 + i % 18, y, fill=far if y < 112 else skyline)
    for i in range(7):
        c.create_line(207+i*2, 100+i*3, 238-i*3, 100+i*3, fill="#997F51")
    c.create_polygon(21, 99, 96, 101, 81, 111, 32, 109, fill=WELL)
    c.create_rectangle(43, 91, 75, 101, fill=WELL, outline="")
    c.create_line(50, 89, 50, 72, 82, 97, fill=WELL)
    c.create_line(41, 91, 78, 91, fill=BRASS)
    for x in range(48, 71, 5):
        c.create_line(x, 94, x, 97, fill=PATINA)
    c.scale("all", 0, 0, scale, scale)
    return c


class ViewTab(tk.Canvas):
    """Focusable navigation with a bevel, selection marker and a view-specific pictogram."""
    def __init__(self, parent, number, command, scale):
        super().__init__(parent, bg=NAVY, height=round(42*scale), highlightthickness=0,
                         takefocus=True, cursor="hand2")
        self.number, self.command, self.scale_factor = number, command, scale
        self.selected = self.hover = False
        for event in ("<Configure>", "<FocusIn>", "<FocusOut>", "<Enter>", "<Leave>"):
            self.bind(event, self.draw)
        self.bind("<Button-1>", lambda e: self.focus_set())
        self.bind("<ButtonRelease-1>", lambda e: self.invoke() if (
            0 <= e.x < self.winfo_width() and 0 <= e.y < self.winfo_height()) else None)
        self.bind("<Return>", self.invoke)
        self.bind("<space>", self.invoke)

    def invoke(self, event=None):
        self.command()
        return "break"

    def draw(self, event=None):
        if event and event.type in (tk.EventType.Enter, tk.EventType.Leave):
            self.hover = event.type == tk.EventType.Enter
        self.delete("all")
        width = self.winfo_width() / self.scale_factor
        color = PATINA if self.selected else IVORY
        edge = PATINA if self.selected else EDGE
        fill = "#254953" if self.hover else "#193C46" if self.selected else NAVY
        self.create_polygon(1, 1, width-10, 1, width-2, 9, width-2, 40, 1, 40,
                            outline=IVORY if self.tk.call("focus") == str(self) else edge, fill=fill)
        if self.selected:
            self.create_polygon(1, 1, 5, 1, 5, 40, 1, 40, fill=PATINA)
            self.create_polygon(width-9, 1, width-2, 1, width-2, 8, fill=PATINA)
        icons = (
            ((15, 12, 24, 15, 33, 12, 33, 27, 24, 30, 15, 27, 15, 12), (24, 15, 24, 30),
             (17, 17, 22, 19), (17, 21, 22, 23), (26, 19, 31, 17), (26, 23, 31, 21)),
            ((14, 14, 21, 11, 27, 14, 34, 11, 34, 27, 27, 30, 21, 27, 14, 30, 14, 14),
             (21, 11, 21, 27), (27, 14, 27, 30), (16, 23, 19, 20), (23, 19, 26, 22), (29, 21, 32, 18)),
            ((16, 11, 30, 11, 30, 17), (16, 11, 16, 30, 30, 30, 30, 25),
             (20, 21, 24, 25, 34, 15)),
        )
        for line in icons[self.number]:
            self.create_line(*line, fill=PATINA if self.selected else BRASS, width=max(1, self.scale_factor))
        self.create_text(47, 20, anchor="w", text=VIEWS[self.number], font=("Georgia", 12), fill=color)
        self.create_text(width-16, 21, anchor="e", text=f"Ctrl + {self.number+1}",
                         font=SMALL, fill=PATINA if self.selected else MIST)
        self.scale("all", 0, 0, self.scale_factor, self.scale_factor)


class Desk:
    def __init__(self, root):
        self.root = root
        self.store = engine.open_store()
        self.snapshot = None
        self.history = []
        self.view, self.page = 0, 0
        self.drafts = {}
        self.world = None
        self.busy = False
        self.messages = Queue()
        self.scale = root.winfo_fpixels("1i") / 96
        root.title("Story Agent 3")
        root.configure(bg=NAVY)
        window_icon(root)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        width = min(self.px(1170), sw - 48)
        height = min(self.px(830), sh - 104)
        root.geometry(f"{width}x{height}")
        root.minsize(min(self.px(840), width), min(self.px(570), height))
        root.protocol("WM_DELETE_WINDOW", self.close)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Treeview", font=UI, rowheight=self.px(37), fieldbackground=NAVY,
                        background=NAVY, foreground=IVORY, borderwidth=0,
                        bordercolor=NAVY, lightcolor=NAVY, darkcolor=NAVY)
        style.map("Treeview", background=[("selected", PATINA)], foreground=[("selected", WELL)],
                  bordercolor=[("focus", BRASS)])
        style.configure("TCombobox", padding=7, arrowsize=self.px(16), background=ENAMEL,
                        arrowcolor=BRASS, darkcolor=EDGE, lightcolor=EDGE, bordercolor=EDGE)
        style.map("TCombobox", fieldbackground=[("readonly", WELL), ("disabled", WELL)],
                  background=[("active", EDGE)], bordercolor=[("focus", PATINA)],
                  foreground=[("disabled", MIST), ("readonly", IVORY)],
                  selectbackground=[("readonly", WELL)], selectforeground=[("readonly", IVORY)])
        for prefix, trough, thumb, hover in (("", NAVY, EDGE, PATINA), ("Page.", PAPER, RULE, TEAL)):
            name = prefix + "Vertical.TScrollbar"
            style.layout(name, [("Vertical.Scrollbar.trough", {"sticky": "nswe", "children": [
                ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
            style.configure(name, arrowsize=self.px(10), troughcolor=trough, gripcount=0,
                            background=thumb, bordercolor=trough, lightcolor=trough, darkcolor=trough)
            style.map(name, background=[("disabled", trough), ("active", hover)])
        style.configure("Horizontal.TProgressbar", background=PATINA, troughcolor=WELL,
                        bordercolor=EDGE, darkcolor=PATINA, lightcolor=PATINA)
        for key, value in (("font", UI), ("background", WELL), ("foreground", IVORY),
                           ("selectBackground", PATINA), ("selectForeground", WELL)):
            root.option_add("*TCombobox*Listbox." + key, value)
        self.list_font = tkfont.Font(root=root, font=UI)
        self.header()
        self.footer()
        self.setup = frame(root, NAVY)
        self.work = frame(root)
        self.build_setup()
        self.build_workspace()
        for key, action in (("<Control-n>", self.new), ("<F5>", self.reload),
                            ("<Control-Shift-S>", self.export_world),
                            ("<Control-s>", self.export), ("<Control-l>", self.projects.focus_set)):
            root.bind(key, lambda e, fn=action: (fn(), "break")[1])
        for index in range(3):
            root.bind(f"<Control-Key-{index+1}>", lambda e, i=index: self.show_view(i))
        root.bind("<Escape>", lambda e: self.cancel_setup())
        self.refresh_projects()
        if self.names:
            self.open_project(self.names[0])
        else:
            self.new()

    def px(self, value):
        return round(value * self.scale)

    def header(self):
        strip = frame(self.root, NAVY, padx=self.px(16), pady=self.px(10))
        strip.pack(fill="x")
        brand = frame(strip, width=self.px(RAIL-7), height=self.px(50))
        brand.pack(side="left")
        brand.pack_propagate(False)
        compass(brand, self.px(50)).pack(side="left", padx=(0, self.px(10)))
        mark = frame(brand)
        mark.pack(side="left")
        label(mark, caps("Torrid    /    Vey"), ("Segoe UI", 8, "bold"), BRASS).pack(anchor="w")
        label(mark, "Story Agent 3", ("Georgia", 18)).pack(anchor="w")
        self.add = button(strip, "New project", self.new, "brass")
        self.add.pack(side="right")
        self.reload_btn = button(strip, "Reload", self.reload, "ghost")
        self.reload_btn.pack(side="right", padx=8)
        self.rpg = tk.BooleanVar(self.root, value=True)
        self.logic = tk.BooleanVar(self.root, value=True)
        self.unslop = tk.BooleanVar(self.root, value=False)
        self.writing = tk.Menubutton(strip, text="Writing  ▾", font=BOLD, bg=ENAMEL, fg=PATINA,
                                     activebackground=EDGE, activeforeground=IVORY, takefocus=True,
                                     bd=0, padx=10, pady=7, cursor="hand2", highlightthickness=1,
                                     highlightbackground=EDGE, highlightcolor=BRASS)
        self.writing.pack(side="right", padx=(8, 0))
        menu = tk.Menu(self.writing, tearoff=False, font=UI, bg=NAVY, fg=IVORY,
                       activebackground=PATINA, activeforeground=WELL, selectcolor=BRASS)
        self.writing.configure(menu=menu)
        for title, flag in (("Action RPG", self.rpg), ("Story logic", self.logic),
                            ("Unslop line edit", self.unslop)):
            menu.add_checkbutton(label=title, variable=flag)
        menu.add_separator()
        menu.add_command(label="Check premise…", command=self.check_premise)
        label(strip, caps("Project"), CAP, BRASS).pack(side="left", padx=(4, 10))
        self.projects = ttk.Combobox(strip, state="readonly", width=12, font=UI, height=14)
        self.projects.pack(side="left", fill="x", expand=True)
        self.projects.bind("<<ComboboxSelected>>", lambda e: self.open_project(self.projects.get()))
        frame(self.root, BRASS, height=1).pack(fill="x")

    def footer(self):
        strip = frame(self.root, WELL, padx=18, pady=6)
        strip.pack(side="bottom", fill="x")
        notice = ("Projects are saved locally. Premise checks, world generation and scene writing "
                  "send text to your signed-in Codex account.")
        notice = label(strip, notice, SMALL, MIST)
        notice.pack(fill="x")
        notice.bind("<Configure>", lambda e: notice.configure(wraplength=max(50, e.width-4)))
        row = frame(self.root, NAVY, padx=18, pady=6)
        row.pack(side="bottom", fill="x")
        self.elapsed = label(row, "", CAP, BRASS)
        self.elapsed.pack(side="right", padx=(10, 0))
        self.progress = ttk.Progressbar(row, mode="indeterminate", length=self.px(100))
        self.signal = label(row, "◆", SMALL, PATINA)
        self.signal.pack(side="left", padx=(0, 9))
        self.status = label(row, "", UI, IVORY)
        self.status.pack(side="left", expand=True, fill="x")
        frame(self.root, EDGE, height=1).pack(side="bottom", fill="x")

    def build_setup(self):
        side = frame(self.setup, NAVY, width=self.px(RAIL))
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        harbour(side, self.scale).pack(fill="x")
        inner = frame(side, padx=24)
        inner.pack(fill="x", expand=True)
        label(inner, caps("A starting point"), CAP, BRASS).pack(anchor="w")
        label(inner, EXAMPLE, ("Georgia", 15, "italic"), IVORY,
              wraplength=self.px(218)).pack(anchor="w", pady=(14, 20))
        self.example_btn = button(inner, "Use this premise", self.use_example)
        self.example_btn.pack(anchor="w")
        base = frame(self.setup, ENAMEL, padx=self.px(14), pady=self.px(14))
        base.pack(fill="both", expand=True)
        self.form = frame(folio(base, self.px(12)), padx=self.px(18), pady=self.px(6))
        self.form.pack(fill="both", expand=True)
        label(self.form, "Begin a story", ("Georgia", 24), INK).pack(anchor="w")
        label(self.form, caps("Project name"), CAP, OXBLOOD).pack(anchor="w", pady=(14, 5))
        name_field = frame(self.form, "#FCF6E8", padx=12, highlightthickness=1, highlightbackground=RULE)
        name_field.pack(fill="x")
        self.name = tk.Entry(name_field, font=SERIF, bg=name_field["bg"], fg=INK, bd=0,
                             highlightthickness=0, selectbackground=TEAL, disabledbackground=name_field["bg"],
                             insertbackground=INK)
        self.name.pack(fill="x", ipady=6)
        self.name.bind("<FocusIn>", lambda e: name_field.configure(highlightbackground=OXBLOOD))
        self.name.bind("<FocusOut>", lambda e: name_field.configure(highlightbackground=RULE))
        row = frame(self.form)
        row.pack(fill="x", pady=(9, 6))
        self.source = label(row, caps("Premise"), CAP, OXBLOOD)
        self.source.pack(side="left")
        self.load_btn = button(row, "Open world file…", self.load_world, "paper")
        self.load_btn.pack(side="right")
        field = frame(self.form)
        scroll = ttk.Scrollbar(field, style="Page.Vertical.TScrollbar")
        scroll.pack(side="right", fill="y")
        self.premise = editor(field, paper=True, height=1, yscrollcommand=scroll.set)
        scroll.configure(command=self.premise.yview)
        self.premise.configure(bg="#FCF6E8")
        self.premise.bind("<Control-Return>", lambda e: (self.create(), "break")[1])
        actions = frame(self.form)
        actions.pack(side="bottom", fill="x", pady=(5, 0))
        self.hint = label(self.form, "Describe the people, place and conflict, or open a JSON world from disk.",
                          SMALL, QUIET)
        self.hint.pack(side="bottom", fill="x", pady=7)
        self.hint.bind("<Configure>", lambda e: self.hint.configure(wraplength=max(50, e.width-4)))
        field.pack(fill="both", expand=True)
        self.premise.pack(fill="both", expand=True)
        self.create_btn = button(actions, "Create project", self.create, "primary")
        self.create_btn.pack(side="right")
        self.cancel = button(actions, "Cancel", self.cancel_setup, "paper")
        self.cancel.pack(side="right", padx=8)

    def build_workspace(self):
        side = frame(self.work, NAVY, width=self.px(RAIL))
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        scene = harbour(side, self.scale)
        scene.pack(fill="x", pady=(0, self.px(9)))
        self.clock = label(scene, "", ("Georgia", 15), IVORY)
        self.clock.place(x=self.px(16), y=self.px(11))
        self.revision = label(scene, "", SMALL, BRASS)
        self.revision.place(x=self.px(16), y=self.px(35))
        # On short windows, replace the river with a dial tied to the story's clock.
        self.dial = tk.Canvas(scene, width=self.px(56), height=self.px(56),
                              bg=ENAMEL, highlightthickness=0)

        def resize_scene(event):
            compact = event.height < self.px(535)
            height = self.px(63 if compact else 132)
            if int(scene["height"]) != height:
                scene.configure(height=height)
                scene.itemconfigure("all", state="hidden" if compact else "normal")
                if compact:
                    self.dial.place(x=self.px(205), y=self.px(4))
                else:
                    self.dial.place_forget()

        side.bind("<Configure>", resize_scene)
        self.nav = []
        for i in range(len(VIEWS)):
            btn = ViewTab(side, i, lambda n=i: self.show_view(n), self.scale)
            btn.pack(fill="x", padx=self.px(12), pady=1)
            self.nav.append(btn)
        self.index_title = label(side, "", CAP, BRASS)
        self.index_title.pack(anchor="w", padx=20, pady=(16, 6))
        self.export_btn = button(side, "Export manuscript…", self.export)
        self.export_btn.pack(side="bottom", fill="x", padx=self.px(14), pady=12)
        listing = frame(side)
        listing.pack(fill="both", expand=True, padx=self.px(12))
        scroll = ttk.Scrollbar(listing)
        scroll.pack(side="right", fill="y")
        self.index = ttk.Treeview(listing, show="tree", selectmode="browse",
                                  height=1, yscrollcommand=scroll.set)
        self.index.column("#0", minwidth=1, width=1, stretch=True)
        self.index.pack(fill="both", expand=True)
        self.index.tag_configure("hold", foreground=RED)
        self.index.bind("<<TreeviewSelect>>", self.select_page)
        scroll.configure(command=self.index.yview)
        right = frame(self.work, ENAMEL, padx=self.px(14), pady=self.px(13))
        right.pack(fill="both", expand=True)
        compose = frame(right)
        compose.pack(side="bottom", fill="x", pady=(self.px(11), 0))
        self.brief_label = label(compose, "", CAP, BRASS)
        self.brief_label.pack(anchor="w", pady=(0, 6))
        submit = frame(compose)
        submit.pack(side="right", padx=(12, 0))
        self.write_btn = button(submit, "Write scene", self.write, "primary")
        self.write_btn.pack()
        label(submit, "Ctrl + Enter", SMALL, MIST).pack(pady=(4, 0))
        scroll = ttk.Scrollbar(compose)
        scroll.pack(side="right", fill="y")
        self.brief = editor(compose, height=3, yscrollcommand=scroll.set)
        scroll.configure(command=self.brief.yview)
        self.brief.pack(fill="x", expand=True)
        self.brief.bind("<Control-Return>", lambda e: (self.write(), "break")[1])
        page = folio(right, self.px(12))
        self.toolbar = row = frame(page, padx=20, pady=4)
        row.pack(fill="x")
        self.copy_btn = button(row, "Copy page", self.copy, "paper")
        self.copy_btn.pack(side="right")
        self.reuse_btn = button(row, "Use brief", self.reuse_brief, "paper")
        self.world_btn = button(row, "Export world…", self.export_world, "paper")
        self.section = label(row, "", CAP, OXBLOOD)
        self.section.pack(side="left", fill="x", expand=True)
        self.rule = frame(page, RULE, height=1)
        self.rule.pack(fill="x", padx=20, pady=4)
        area = frame(page)
        area.pack(fill="both", expand=True)
        scroll = ttk.Scrollbar(area, style="Page.Vertical.TScrollbar")
        scroll.pack(side="right", fill="y")
        self.reader = editor(area, paper=True, height=1, yscrollcommand=scroll.set, takefocus=True)
        self.reader.configure(highlightbackground=PAPER, undo=False)
        self.reader.pack(fill="both", expand=True)
        self.reader.bind("<Configure>", self.fit_page)
        scroll.configure(command=self.reader.yview)
        self.reader.tag_configure("gap", font=("Georgia", 3), spacing1=0, spacing2=0, spacing3=0)
        for tag, font, color, gap in (
                ("title", ("Georgia", 24), INK, 15),
                ("subtitle", ("Georgia", 16), TEAL, 5),
                ("small", UI, QUIET, 9), ("body", SERIF, INK, 9),
                ("note", ("Georgia", 12, "italic"), QUIET, 8),
                ("heading", CAP, OXBLOOD, 5), ("issue", BOLD, OXBLOOD, 8)):
            self.reader.tag_configure(tag, font=font, foreground=color, spacing3=gap,
                                      spacing1=12 if tag in ("heading", "subtitle") else 0)

    def set_time(self, minute):
        self.clock.configure(text=clock(minute))
        dial = self.dial
        dial.delete("all")
        if type(minute) is not int or minute < 0:
            return
        dial.create_oval(4, 4, 52, 52, outline=BRASS, fill=NAVY)
        for hour in range(12):
            x, y = sin(hour*pi/6), cos(hour*pi/6)
            depth = 17 if hour % 3 == 0 else 20
            dial.create_line(28+depth*x, 28-depth*y, 28+22*x, 28-22*y, fill=BRASS)
        for cycle, length, color in ((720, 12, IVORY), (60, 18, PATINA)):
            angle = 2*pi*(minute % cycle)/cycle
            dial.create_line(28, 28, 28+length*sin(angle), 28-length*cos(angle),
                             fill=color, width=self.px(2))
        dial.create_oval(26, 26, 30, 30, fill=BRASS, outline="")
        dial.scale("all", 0, 0, self.scale, self.scale)

    def fit_page(self, event):
        padding = max(self.px(14), (event.width - self.px(722)) // 2)
        if int(self.reader["padx"]) != padding:
            self.reader.configure(padx=padding)
            self.toolbar.configure(padx=padding)
            self.rule.pack_configure(padx=padding)

    def say(self, text, error=False):
        self.signal.configure(text="!" if error else "◆", fg=RED if error else BRASS if self.busy else PATINA)
        self.status.configure(text=" ".join(str(text).split()), fg=RED if error else IVORY)

    def fail(self, error, parent=None):
        detail = str(error).strip() or type(error).__name__
        self.say(detail, True)
        messagebox.showerror("Story Agent 3", detail[:1800], parent=parent or self.root)

    def check_premise(self):
        """Check standalone text without opening, creating or reloading a project."""
        if self.busy:
            return
        window = tk.Toplevel(self.root, bg=ENAMEL)
        window.title("Check premise   ·   Story Agent 3")
        window.transient(self.root)
        w, h = min(self.px(735), self.root.winfo_width()), min(self.px(565), self.root.winfo_height())
        window.geometry(f"{w}x{h}")
        window.minsize(min(w, self.px(480)), min(h, self.px(360)))
        header = frame(window, NAVY, padx=22, pady=12)
        header.pack(fill="x")
        compass(header, self.px(36)).pack(side="left", padx=(0, 12))
        heading = label(header, "", ("Georgia", 18))
        heading.pack(side="left")
        frame(window, BRASS, height=1).pack(fill="x")
        note = label(window, "", UI, IVORY)
        note.pack(fill="x", padx=22, pady=12)
        note.bind("<Configure>", lambda e: note.configure(wraplength=max(50, e.width-4)))
        actions = frame(window, padx=22, pady=12)
        actions.pack(side="bottom", fill="x")
        primary = button(actions, "", None, "primary")
        primary.pack(side="right")
        button(actions, "Close", window.destroy).pack(side="right", padx=8)
        back = button(actions, "Edit premise", lambda: show(False))
        area = frame(window, padx=22)
        area.pack(fill="both", expand=True)
        scroll = ttk.Scrollbar(area)
        scroll.pack(side="right", fill="y")
        source = editor(area, height=1, yscrollcommand=scroll.set)
        report = editor(area, paper=True, height=1, yscrollcommand=scroll.set)
        report.configure(undo=False)
        report.tag_configure("heading", font=BOLD, foreground=OXBLOOD, spacing3=5)

        def show(reading):
            if reading:
                source.pack_forget()
                heading.configure(text="Premise report")
                note.configure(text="Copy the report before closing. It isn’t saved to a project.", fg=IVORY)
                primary.configure(text="Copy report", command=copy_report)
                back.pack(side="left")
                box = report
            else:
                report.pack_forget()
                heading.configure(text="Check premise")
                note.configure(text="Type or paste a premise. Checking sends this text to your signed-in "
                               "Codex account. Your projects stay unchanged.", fg=IVORY)
                primary.configure(text="Check premise", command=submit)
                back.pack_forget()
                box = source
            scroll.configure(command=box.yview)
            box.pack(fill="both", expand=True)
            window.deiconify()
            window.grab_set()
            box.focus_set()

        def copy_report():
            self.root.clipboard_clear()
            self.root.clipboard_append(report.get("1.0", "end-1c"))
            note.configure(text="Report copied to the clipboard.", fg=PATINA)

        def done(text):
            replace(report, text)
            # Emphasize the question at each section break without changing copied text.
            lines = text.split("\n")
            for i in range(2, len(lines) - 1):
                if not lines[i-1] and lines[i] and lines[i+1]:
                    report.tag_add("heading", f"{i+1}.0", f"{i+1}.end")
            report.configure(state="disabled")
            show(True)
            self.say("Premise checked. Your projects are unchanged.")

        def failed(error):
            show(False)
            self.fail(error, parent=window)

        def submit():
            if self.busy:
                return
            text = source.get("1.0", "end-1c").strip()
            if not text:
                note.configure(text="Enter a premise before checking. This text goes to your signed-in "
                               "Codex account.", fg=RED)
                source.focus_set()
                return
            window.grab_release()
            window.withdraw()
            self.run("Checking the premise with Codex…", lambda status: engine.check_premise(text),
                     done, on_error=failed)

        source.bind("<Control-Return>", lambda e: (submit(), "break")[1])
        window.bind("<Escape>", lambda e: window.destroy())
        show(False)

    def refresh_projects(self):
        self.names = self.store.list_projects()
        self.projects.configure(values=self.names, state="readonly" if self.names else "disabled")

    def save_brief(self):
        if self.snapshot:
            self.drafts[self.snapshot["name"]] = self.brief.get("1.0", "end-1c")

    def new(self):
        if self.busy:
            return
        self.save_brief()
        self.work.pack_forget()
        self.setup.pack(fill="both", expand=True)
        self.projects.set("Open a saved project" if self.names else "No saved projects")
        self.root.title("New project   ·   Story Agent 3")
        self.add.configure(state="disabled")
        self.cancel.configure(state="normal" if self.snapshot else "disabled")
        self.name.focus_set()
        self.say("Start from a premise or import a world. Importing a file works offline.")

    def cancel_setup(self):
        if not self.busy and self.setup.winfo_manager() and self.snapshot:
            self.open_project(self.snapshot["name"], self.view, self.page)

    def use_example(self):
        if self.world is not None:
            self.use_premise()
        if self.premise.get("1.0", "end-1c").strip() and not messagebox.askyesno(
                "Use example", "Replace your current premise with the example?", parent=self.root):
            return
        replace(self.premise, EXAMPLE)
        (self.premise if self.name.get().strip() else self.name).focus_set()

    def use_premise(self):
        if self.world is not None:
            replace(self.premise, self.previous_premise)
            if self.name.get() == self.suggested:
                self.name.delete(0, "end")
        self.world = None
        self.source.configure(text=caps("Premise"))
        self.hint.configure(text="Describe the people, place and conflict, or open a JSON world from disk.")
        self.load_btn.configure(text="Open world file…")
        self.create_btn.configure(text="Create project")
        self.premise.focus_set()

    def load_world(self):
        if self.world is not None:
            self.use_premise()
            return
        file = filedialog.askopenfilename(parent=self.root, title="Choose a world bible",
                                          initialdir=HERE / "Worlds", filetypes=[("World bible", "*.json")])
        if not file:
            return
        path = Path(file)
        try:
            bible = json.loads(path.read_text(encoding="utf-8-sig"))
            # Preview a harmless scene to validate the starting bible before import.
            ledger.preview(bible, {})
        except Exception as error:
            self.fail(error)
            return
        self.previous_premise = self.premise.get("1.0", "end-1c")
        self.world = bible
        self.suggested = None
        if not self.name.get().strip():
            candidate = path.stem
            counter = 2
            while candidate in self.names:
                candidate = f"{path.stem} ({counter})"
                counter += 1
            self.suggested = candidate
            self.name.delete(0, "end")
            self.name.insert(0, candidate)
        self.source.configure(text=caps("World preview"))
        self.load_btn.configure(text="Use a premise")
        self.create_btn.configure(text="Import project")
        replace(self.premise, bible["premise"])
        self.premise.configure(state="disabled")
        self.hint.configure(text=f'{path.name}    ·    {len(bible["characters"])} characters    ·    '
                                 f'{len(bible["factions"])} factions    ·    {clock(bible["minute"])}')
        self.name.focus_set()
        self.name.selection_range(0, "end")

    def create(self):
        if self.busy or not self.setup.winfo_manager():
            return
        name = self.name.get().strip()
        premise = self.premise.get("1.0", "end-1c").strip()
        if not name or name in self.names:
            self.name.focus_set()
            self.say("This project already exists. Choose another name." if name
                     else "Give your project a name.", True)
            return
        if not premise:
            self.premise.focus_set()
            self.say("Enter a premise or choose a world file.", True)
            return
        bible = self.world
        rpg = self.rpg.get()

        def make(status):
            if bible is None:
                status("Building the world and its characters with Codex…")
            return self.store.create(name, bible if bible is not None else engine.seed(premise, rpg=rpg))

        def done(result):
            self.name.delete(0, "end")
            self.use_premise()
            replace(self.premise, "")
            self.refresh_projects()
            self.open_project(result["name"], 1)
            self.say("Project created. Give the writer a brief for the opening scene.")
            self.brief.focus_set()

        self.run("Creating the project…", make, done)

    def reload(self):
        if self.busy:
            return
        try:
            self.refresh_projects()
            if self.work.winfo_manager():
                self.open_project(self.snapshot["name"], self.view, self.page)
            else:
                self.say("Project list refreshed.")
        except Exception as error:
            self.fail(error)

    def open_project(self, name, view=None, page=None):
        if self.busy:
            return
        self.save_brief()
        try:
            snapshot = self.store.read(name)
            history = self.store.history(name)
        except Exception as error:
            self.projects.set(self.snapshot["name"] if self.snapshot else "")
            self.fail(error)
            return
        self.snapshot, self.history = snapshot, history
        self.sources, self.changes = world_history(snapshot["scenes"], self.store.opening(name))
        self.accepted = [attempt for attempt in history if attempt["accepted"]]
        self.setup.pack_forget()
        self.work.pack(fill="both", expand=True)
        self.projects.set(name)
        self.root.title(f"{name}   ·   Story Agent 3")
        self.add.configure(state="normal")
        self.export_btn.configure(state="normal" if snapshot["scenes"] else "disabled")
        self.set_time(snapshot["bible"]["minute"])
        n = snapshot["revision"]
        held = len(history) - len(self.accepted)
        self.revision.configure(text=f"Revision {n}    ·    {held} held draft{'s' if held != 1 else ''}")
        self.brief_label.configure(text=f"SCENE {n+1:02}     /     What should happen next?")
        replace(self.brief, self.drafts.get(name, ""))
        if view is None:
            view = 0 if n else 1
        self.show_view(view, page)
        self.say("Press Ctrl + L to switch projects or F5 to reload the saved story.")

    def write(self):
        if self.busy or not self.work.winfo_manager():
            return
        submitted = self.brief.get("1.0", "end-1c")
        brief = submitted.strip()
        if not brief:
            self.say("Describe what you want the next scene to do.", True)
            self.brief.focus_set()
            return
        name = self.snapshot["name"]
        rpg, logic, unslop = self.rpg.get(), self.logic.get(), self.unslop.get()

        def done(result):
            if result["accepted"]:
                replace(self.brief, "")
                self.open_project(name, 0)
                self.say("Scene accepted. The manuscript and world bible have been updated.")
            else:
                self.open_project(name, 2)
                self.say("Held for review. The manuscript and world are unchanged. Edit the brief to try again.", True)

        def failed(error):
            # A retry may have failed after earlier attempts were recorded.
            self.open_project(name, self.view, self.page)
            replace(self.brief, submitted)
            self.save_brief()
            self.fail(error)

        self.run("Preparing the next scene…",
                 lambda status: engine.write(self.store, name, brief, status=status, rpg=rpg,
                                             logic=logic, unslop=unslop), done, on_error=failed)

    def run(self, message, task, done, *, on_error=None):
        # The ledger owns a locked, thread-safe connection. Only this thread touches Tk.
        self.busy = True
        self.started = time.monotonic()
        controls = (self.add, self.projects, self.reload_btn, self.name, self.example_btn,
                    self.load_btn, self.premise, self.cancel, self.create_btn, self.brief,
                    self.write_btn, self.export_btn, self.reuse_btn, self.world_btn, self.writing)
        states = [(widget, str(widget["state"])) for widget in controls]
        for widget in controls:
            widget.configure(state="disabled")
        self.say(message)
        self.progress.pack(side="right", before=self.status)
        self.progress.start()

        def work():
            try:
                result = task(lambda text: self.messages.put(("progress", text)))
                self.messages.put(("result", result))
            except Exception as error:
                self.messages.put(("error", error))

        def poll():
            minutes, seconds = divmod(int(time.monotonic() - self.started), 60)
            self.elapsed.configure(text=f"{minutes}:{seconds:02}")
            while True:
                try:
                    kind, value = self.messages.get_nowait()
                except Empty:
                    self.root.after(100, poll)
                    return
                if kind == "progress":
                    self.say(value)
                    continue
                self.progress.stop()
                self.progress.pack_forget()
                self.elapsed.configure(text="")
                for widget, state in states:
                    widget.configure(state=state)
                self.busy = False
                if kind == "error":
                    (on_error or self.fail)(value)
                else:
                    try:
                        done(value)
                    except Exception as error:
                        self.fail(error)
                return

        threading.Thread(target=work, daemon=True).start()
        poll()

    def index_row(self, number, title, held=False):
        text = " ".join(title.split())
        available = self.px(210)
        if self.list_font.measure(text) > available:
            length = min(len(text), 80)
            while length and self.list_font.measure(text[:length] + "…") > available:
                length -= 1
            text = text[:length].rstrip() + "…"
        self.index.insert("", "end", iid=str(number), text=text,
                          tags=("hold",) if held else ())

    def show_view(self, view, page=None):
        if not self.work.winfo_manager():
            return
        self.view = view
        for i, btn in enumerate(self.nav):
            btn.selected = i == view
            btn.draw()
        headings = ("Accepted scenes", "Current world", "Newest attempts first")
        self.index_title.configure(text=caps(headings[view]))
        self.index.delete(*self.index.get_children())
        if view == 0:
            for i, scene in enumerate(self.snapshot["scenes"]):
                self.index_row(i, f'{i+1:02}   ·   {scene["title"]}')
        elif view == 1:
            for i, topic in enumerate(TOPICS):
                self.index_row(i, topic)
        else:
            for i, item in reversed(list(enumerate(self.history))):
                accepted = item["accepted"]
                title = f'#{i+1:02}   {"Accepted" if accepted else "Held"}   ·   {item["scene"].get("title", "Draft")}'
                self.index_row(i, title, not accepted)
        count = len(self.index.get_children())
        if page is None:
            page = 0 if view == 1 else count - 1
        self.page = max(0, min(page, count - 1))
        if count:
            self.index.selection_set(str(self.page))
            self.index.focus(str(self.page))
            self.index.see(str(self.page))
        self.render()

    def select_page(self, event):
        current = self.index.selection()
        if current and int(current[0]) != self.page:
            self.page = int(current[0])
            self.render()

    def line(self, text, tag="body"):
        # Preserve the original blank lines for copying while shortening their height.
        for row in (str(text) + "\n").splitlines(keepends=True):
            self.reader.insert("end", row, tag if row.strip() else "gap")

    def render(self):
        self.reader.configure(state="normal")
        self.reader.delete("1.0", "end")
        self.reuse_btn.pack_forget()
        self.world_btn.pack_forget()
        self.copy_btn.configure(text="Copy page")
        self.section.configure(text=caps(VIEWS[self.view]), fg=OXBLOOD)
        if self.view == 1:
            self.world_btn.pack(side="right", before=self.section, padx=(0, 6))
            self.world_page()
        elif self.view == 0 and self.snapshot["scenes"]:
            scene = self.snapshot["scenes"][self.page]
            review = self.accepted[self.page]["review"] if self.page < len(self.accepted) else {}
            self.scene_page(scene, review, self.page+1, True)
        elif self.view == 2 and self.history:
            item = self.history[self.page]
            self.scene_page(item["scene"], item["review"], item["revision"]+1, item["accepted"])
        else:
            self.line("Your opening scene" if self.view == 0 else "No attempts yet", "title")
            self.line("Write a brief below to start. Accepted scenes go into the manuscript. "
                      "Open Reviews for every draft and the reasons behind each decision.")
        self.reader.configure(state="disabled")
        self.reader.yview_moveto(0)

    def scene_page(self, scene, review, number, accepted):
        prose = scene.get("text") or ""
        words = review.get("words", len(str(prose).split()))
        state = "ACCEPTED" if accepted else "HELD FOR REVIEW"
        self.section.configure(text=f"SCENE {number:02}    /    {state}    ·    {words} words",
                               fg=TEAL if accepted else OXBLOOD)
        self.line(scene.get("title") or "Untitled draft", "title")
        if self.view == 0:
            self.copy_btn.configure(text="Copy scene")
            self.line(prose)
        else:
            self.line(f"Attempt {self.page+1} of {len(self.history)} in this project", "small")
            if scene.get("brief"):
                self.reuse_btn.pack(side="right", before=self.section, padx=(0, 6))
            if not accepted:
                self.line("This draft never entered the manuscript. Its events did not change the world.", "issue")
                self.line("REASONS FOR THE HOLD", "heading")
                for issue in review.get("issues") or ["The editor requested a revision."]:
                    source = "Automatic check" if issue in review.get("automatic", []) else "Editor"
                    self.line(f"{source}   ·   {issue}")
        note, proposed = check_evidence(review)
        if note:
            self.line("EDITOR’S CHECK", "heading")
            self.line(note, "note")
        if self.view == 2 and review.get("logic_note"):
            self.line("STORY LOGIC", "heading")
            self.line(review["logic_note"], "small")
        if scene.get("brief"):
            self.line("AUTHOR’S BRIEF", "heading")
            self.line(scene["brief"], "small")
        if self.view == 2:
            title = "ACCEPTED SCENE" if accepted else "HELD DRAFT"
            edit = review.get("line_edit")
            if edit:
                self.line("UNSLOP LINE EDIT", "heading")
                self.line("The draft uses the edit." if edit.get("changed") else
                          "The draft keeps the original wording.", "small")
                if edit.get("gap"):
                    self.line(edit["gap"], "note")
                for warning in edit.get("warnings", []):
                    self.line(warning, "issue")
                # Show each distinct version once, even when the proposal was declined.
                original, proposal = edit.get("original"), edit.get("proposal")
                for version, text in (("ORIGINAL", original), ("PROPOSED EDIT", proposal)):
                    if not text or (version == "PROPOSED EDIT" and text == original):
                        continue
                    if text == prose:
                        title += "    /    " + version
                    else:
                        self.line(version, "heading")
                        self.line(text)
            self.line(title, "heading")
            self.line(prose or "No prose recorded.")
        self.line(f'{"ENDING" if accepted else "PROPOSED ENDING"}    /    {clock(scene.get("end"))}', "heading")
        if scene.get("summary"):
            self.line(scene["summary"], "small")
        events = scene.get("events")
        if events and isinstance(events, list):
            self.event_list(events, "RECORDED EVENTS" if accepted else "DRAFT EVENTS")
        if self.view == 2 and proposed and proposed != events:
            self.event_list(proposed, "EDITOR’S PROPOSED EVENTS")

    def event_list(self, events, title):
        self.line(title, "heading")
        for n, event in enumerate(events, 1):
            if not isinstance(event, dict):
                self.line(f"{n}.  {event}", "small")
                continue
            fields = [str(event[key]) for key in ("who", "what") if event.get(key)]
            action = "   ·   ".join(fields)
            if event.get("to"):
                action += f'   →   {event["to"]}'
            if event.get("why"):
                action += ("\n" if action else "") + str(event["why"])
            self.line(f'{n:02}    {clock(event.get("minute"))}    /    {str(event.get("op", "")).upper()}\n{action}', "small")

    def world_page(self):
        bible = self.snapshot["bible"]
        self.section.configure(text=f'WORLD BIBLE    /    REVISION {self.snapshot["revision"]}')
        self.line(TOPICS[self.page], "title")
        cast = bible["characters"]
        if self.page == 0:
            self.line(bible["premise"])
            self.line("ESTABLISHED FACTS", "heading")
            if not bible["facts"]:
                self.line("No facts recorded yet.", "small")
            for key, fact in bible["facts"].items():
                self.line(key, "subtitle")
                self.line(fact)
                people = [name for name, person in cast.items() if key in person["knows"]]
                self.line("Known by   ·   " + (", ".join(people) or "No one"), "small")
        elif self.page == 1:
            if not cast:
                self.line("No characters recorded yet.")
            for name, person in cast.items():
                self.line(name, "subtitle")
                self.line(f'{"Alive" if person["alive"] else "Deceased"}   ·   {person["at"]}', "small")
                self.line(person["role"])
                carried = [key for key, who in bible["items"].items() if who == name]
                if carried:
                    self.line("Carrying   ·   " + ", ".join(carried), "small")
                self.line("KNOWLEDGE", "heading")
                if not person["knows"]:
                    self.line("No facts recorded.", "small")
                for key in person["knows"]:
                    self.line(f'{key}   ·   {bible["facts"][key]}')
                    self.line(self.sources.get((name, key), "Opening knowledge"), "small")
        elif self.page == 2:
            if not bible["items"]:
                self.line("No items recorded yet.")
            for item, holder in bible["items"].items():
                self.line(item, "subtitle")
                if holder in cast:
                    self.line(f'With {holder}   ·   {cast[holder]["at"]}')
                else:
                    self.line(f"At {holder}")
        elif self.page == 3:
            for name, agenda in bible["factions"].items():
                self.line(name, "subtitle")
                self.line(agenda)
            self.line("RELATIONS", "heading")
            if not bible["relations"]:
                self.line("No relations recorded yet.", "small")
            for edge in bible["relations"]:
                self.line(f'{edge["a"]}   ↔   {edge["b"]}', "subtitle")
                self.line(edge["stance"])
                self.line(edge["reason"], "note")
                changes = self.changes.get(frozenset((edge["a"], edge["b"])), [])
                if changes:
                    self.line(f"Last change   ·   {changes[-1][0]}", "small")
                if len(changes) > 1:
                    self.line("EARLIER STANCES", "heading")
                    for when, stance, reason in reversed(changes[:-1]):
                        self.line(f"{when}   ·   {stance}\n{reason}", "small")
            mentions = [(k, fact) for k, fact in bible["facts"].items() if any(
                re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", fact, re.I)
                for name in bible["factions"])]
            if mentions:
                self.line("FACTS NAMING A FACTION", "heading")
                for k, fact in mentions:
                    self.line(f"{k}   ·   {fact}", "small")
        else:
            if bible.get("routes"):
                self.line("Travel times apply in both directions. Connecting routes add time.", "note")
            else:
                self.line("Open map. Travel between different places takes at least one minute.")
            for edge in bible.get("routes", []):
                self.line(f'{edge["a"]}   ↔   {edge["b"]}', "subtitle")
                n = edge["minutes"]
                self.line(f'{n} minute{"s" if n != 1 else ""}')

    def reuse_brief(self):
        if self.busy or self.view != 2 or not self.history:
            return
        brief = self.history[self.page]["scene"].get("brief", "")
        current = self.brief.get("1.0", "end-1c")
        if current.strip() and current != brief and not messagebox.askyesno(
                "Use this brief", "Replace the brief in the input box with this version?", parent=self.root):
            return
        replace(self.brief, brief)
        self.brief.focus_set()
        self.say("Edit the brief before writing. The scene will start from the current world.")

    def copy(self):
        if self.view == 0 and self.snapshot["scenes"]:
            text = self.snapshot["scenes"][self.page]["text"]
        else:
            text = self.reader.get("1.0", "end-1c").strip()
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        if not self.busy:
            self.say("Copied to the clipboard.")

    def export(self):
        if self.busy or not self.work.winfo_manager() or not self.snapshot["scenes"]:
            return
        self.save_file("Manuscript", ".txt", "Plain text", manuscript(self.snapshot))

    def export_world(self):
        if self.busy or not self.work.winfo_manager():
            return
        text = json.dumps(self.snapshot["bible"], ensure_ascii=False, indent=2) + "\n"
        self.save_file("World bible", ".json", "World bible", text)

    def save_file(self, kind, suffix, description, text):
        title = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", self.snapshot["name"])[:90]
        if suffix == ".json":
            title += f' - revision {self.snapshot["revision"]}'
        path = filedialog.asksaveasfilename(parent=self.root, title=f"Export {kind.lower()} to a new file",
                                            initialfile=f"{kind} - {title}{suffix}", defaultextension=suffix,
                                            filetypes=[(description, "*" + suffix)])
        if not path:
            return
        try:
            target = Path(path)
            if target.suffix.lower() != suffix or ":" in target.name or target.is_reserved():
                raise ValueError(f"Choose a file ending in {suffix}.")
            with target.open("x", encoding="utf-8") as file:
                file.write(text)
            self.say(f"Exported the {kind.lower()} to {target}")
        except FileExistsError:
            self.fail("That file already exists. Choose a new name to keep both copies.")
        except (OSError, ValueError) as error:
            self.fail(error)

    def close(self):
        if self.busy:
            if messagebox.askyesno("Writing in progress", "Minimize the desk while the current request finishes?",
                                   parent=self.root):
                self.root.iconify()
            return
        self.save_brief()
        unsent = any(text.strip() for text in self.drafts.values())
        unsent |= bool(self.previous_premise.strip() if self.world is not None
                       else self.premise.get("1.0", "end-1c").strip())
        if unsent and not messagebox.askokcancel("Unsaved input", "Close and discard the text left in the "
                                                 "input boxes? Saved projects and reviews will remain.",
                                                 parent=self.root):
            return
        self.store.close()
        self.root.destroy()


def main():
    root = tk.Tk()
    root.withdraw()
    try:
        Desk(root)
    except Exception as error:
        messagebox.showerror("Couldn’t open Story Agent 3", str(error), parent=root)
        root.destroy()
        return
    root.deiconify()
    root.mainloop()


if __name__ == "__main__":
    main()
