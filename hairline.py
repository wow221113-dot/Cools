"""
HAIRLINE - on-screen crosshair overlay (Windows)
Run:   python hairline.py          (Python 3.8+ from python.org, no extra installs)
Keys:  F8 = show / hide crosshair      F7 = next screen      F9 = quit
Tip:   games must be in Borderless / Windowed mode for any overlay to show.
Build .exe:  pip install pyinstaller  then  pyinstaller --onefile --noconsole hairline.py
"""
import tkinter as tk
from tkinter import colorchooser, messagebox
import json, os, sys, math, ctypes, subprocess, shutil

WIN = sys.platform == "win32"
KEY = "#010101"                      # transparent key colour
CFG = os.path.join(os.path.expanduser("~"), ".hairline.json")
BG, PANEL, PANEL2, LINE, TXT, MUT, ACC, HOT = "#14102a", "#1d1840", "#272052", "#3d3478", "#f0ecff", "#a9a1d6", "#00f0ff", "#ff3d8b"

if WIN:  # real pixel coordinates on every screen
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

U = 1.0
def px(n): return int(n * U)

def monitors():
    """[(left, top, width, height), ...] main screen first."""
    out = []
    if WIN:
        try:
            from ctypes import wintypes
            cb_t = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(wintypes.RECT), ctypes.c_void_p)
            def cb(h, dc, r, lp):
                rc = r.contents
                out.append((rc.left, rc.top, rc.right - rc.left, rc.bottom - rc.top))
                return 1
            ctypes.windll.user32.EnumDisplayMonitors(None, None, cb_t(cb), 0)
        except Exception:
            out = []
    out.sort(key=lambda m: (m[0] != 0 or m[1] != 0, m[0], m[1]))
    return out

# ---------------------------------------------------------------- shapes (100x100 space)
def L(a, b, c, d): return ("l", a, b, c, d)
def O(r, fill=False, dx=0, dy=0): return ("o", r, fill, dx, dy)
def P(pts, closed=True, fill=False): return ("p", pts, closed, fill)
def A(r, start, ext): return ("a", r, start, ext)

def arms(g, l, skip_top=False):
    a = [] if skip_top else [L(50, 50 - g - l, 50, 50 - g)]
    return a + [L(50, 50 + g, 50, 50 + g + l), L(50 - g - l, 50, 50 - g, 50), L(50 + g, 50, 50 + g + l, 50)]

def body(t, g):
    if t == "classic": return arms(g, 22)
    if t == "tcross": return arms(g, 22, True)
    if t == "hline": return [L(50 - g - 24, 50, 50 - g, 50), L(50 + g, 50, 50 + g + 24, 50)]
    if t == "vline": return [L(50, 50 - g - 24, 50, 50 - g), L(50, 50 + g, 50, 50 + g + 24)]
    if t == "dot": return []
    if t == "circle": return [O(18 + g / 2)]
    if t == "circlecross": return [O(14)] + arms(14 + g, 14)
    if t == "x":
        d, e = g * .7, (g + 22) * .7
        return [L(50 - e, 50 - e, 50 - d, 50 - d), L(50 + e, 50 - e, 50 + d, 50 - d),
                L(50 - e, 50 + e, 50 - d, 50 + d), L(50 + e, 50 + e, 50 + d, 50 + d)]
    if t == "chevron": return [P([(30, 50 + g + 18), (50, 50 + g), (70, 50 + g + 18)], False)]
    if t == "chevron2": return [P([(30, 50 + g + 16), (50, 50 + g), (70, 50 + g + 16)], False),
                                P([(30, 50 + g + 28), (50, 50 + g + 12), (70, 50 + g + 28)], False)]
    if t == "arrow": return [P([(34, 50 + g + 14), (50, 50 + g), (66, 50 + g + 14)], False), L(50, 50 + g + 4, 50, 50 + g + 30)]
    if t == "diamond":
        r = 12 + g; return [P([(50, 50 - r), (50 + r, 50), (50, 50 + r), (50 - r, 50)])]
    if t == "square":
        r = 12 + g; return [P([(50 - r, 50 - r), (50 + r, 50 - r), (50 + r, 50 + r), (50 - r, 50 + r)])]
    if t == "hex":
        r = 14 + g; return [P([(50 + r * math.cos(math.radians(60 * i + 30)), 50 + r * math.sin(math.radians(60 * i + 30))) for i in range(6)])]
    if t == "brackets":
        r, k = 12 + g, 10; a, b = 50 - r, 50 + r
        return [P([(a, a + k), (a, a), (a + k, a)], False), P([(b - k, a), (b, a), (b, a + k)], False),
                P([(a, b - k), (a, b), (a + k, b)], False), P([(b - k, b), (b, b), (b, b - k)], False)]
    if t == "triangle":
        r = 12 + g; return [P([(50, 50 - r), (50 + r, 50 + r * .8), (50 - r, 50 + r * .8)])]
    if t == "sniper":
        s = arms(g + 2, 40) + [O(30)]
        for i in (2, 3):
            d = i * 9
            s += [L(46, 50 + d, 54, 50 + d), L(46, 50 - d, 54, 50 - d), L(50 + d, 46, 50 + d, 54), L(50 - d, 46, 50 - d, 54)]
        return s
    if t == "dotring": return [O(8 + g)]
    if t == "target": return [O(8 + g), O(18 + g), O(28 + g)]
    if t == "star":
        return [L(50 + math.cos(math.radians(i * 45)) * g, 50 + math.sin(math.radians(i * 45)) * g,
                  50 + math.cos(math.radians(i * 45)) * (g + 16), 50 + math.sin(math.radians(i * 45)) * (g + 16)) for i in range(8)]
    if t == "stadia":
        s = arms(g, 32)
        for d in (g + 10, g + 20):
            s += [L(47, 50 - d, 53, 50 - d), L(47, 50 + d, 53, 50 + d), L(50 - d, 47, 50 - d, 53), L(50 + d, 47, 50 + d, 53)]
        return s
    if t == "spike":
        e = g + 24
        return [P([(46, 50 - e), (54, 50 - e), (50, 50 - g)], True, True), P([(46, 50 + e), (54, 50 + e), (50, 50 + g)], True, True),
                P([(50 - e, 46), (50 - e, 54), (50 - g, 50)], True, True), P([(50 + e, 46), (50 + e, 54), (50 + g, 50)], True, True)]
    if t == "dashring": return [A(22 + g / 2, i * 45 + 8, 29) for i in range(8)]
    if t == "ringticks": return [O(22)] + [L(50, 50 - 22, 50, 50 - 12 - g / 2), L(50, 50 + 22, 50, 50 + 12 + g / 2),
                                           L(28, 50, 38 - g / 2, 50), L(72, 50, 62 + g / 2, 50)]
    if t == "cornerdots":
        r = 10 + g; return [O(1.6, True, sx * r, sy * r) for sx in (-1, 1) for sy in (-1, 1)]
    if t == "tripledot": return [O(1.8, True, 0, -10 - g), O(1.8, True, 0, 10 + g), O(1.8, True, -10 - g, 0), O(1.8, True, 10 + g, 0)]
    return []

# name, type, gap, thickness, centre dot, colour
PRESETS = [
    ("Classic", "classic", 5, 2, 0, "#00f0ff"), ("Plus dot", "classic", 8, 2, 1, "#39ff88"),
    ("Tactical T", "tcross", 4, 2, 0, "#ffe14d"), ("Pinpoint", "dot", 0, 3, 1, "#ff3d8b"),
    ("Halo", "circle", 4, 2, 1, "#ffffff"), ("Scope cross", "circlecross", 4, 2, 0, "#b388ff"),
    ("Saltire", "x", 5, 2, 0, "#ff8a3d"), ("Chevron", "chevron", 2, 3, 0, "#ff3d8b"),
    ("Diamond", "diamond", 2, 2, 1, "#00f0ff"), ("Corners", "brackets", 2, 2, 0, "#ffe14d"),
    ("Delta", "triangle", 2, 2, 1, "#39ff88"), ("Longshot", "sniper", 3, 1, 1, "#ff4d4d"),
    ("Bullseye", "dotring", 4, 2, 1, "#ff8a3d"), ("Target", "target", 0, 1.5, 1, "#ffffff"),
    ("Starburst", "star", 4, 2, 1, "#ffe14d"), ("Spikes", "spike", 4, 2, 0, "#ff4d4d"),
    ("Dashed ring", "dashring", 2, 2, 1, "#00f0ff"), ("Hex lock", "hex", 2, 2, 1, "#b388ff"),
    ("Square", "square", 2, 2, 1, "#39ff88"), ("Stadia", "stadia", 5, 1.5, 1, "#ffffff"),
    ("Double chevron", "chevron2", 2, 3, 0, "#00f0ff"), ("Arrow", "arrow", 2, 3, 0, "#ff8a3d"),
    ("Ring ticks", "ringticks", 2, 2, 0, "#39ff88"), ("Four dots", "tripledot", 4, 2, 0, "#ff3d8b"),
    ("Corner dots", "cornerdots", 2, 2, 1, "#ffe14d"), ("Horizon", "hline", 6, 2, 1, "#00f0ff"),
    ("Plumb line", "vline", 6, 2, 1, "#ff3d8b"), ("Micro cross", "classic", 2, 1, 0, "#39ff88"),
    ("Wide gap", "classic", 16, 2, 1, "#ffffff"), ("Thick plus", "classic", 3, 5, 0, "#ff8a3d"),
    ("Red dot", "dot", 0, 4, 1, "#ff2222"), ("Neon X", "x", 8, 3, 1, "#b388ff"),
    ("Fine sniper", "sniper", 6, 1, 0, "#ffe14d"), ("Big halo", "circle", 14, 2, 1, "#39ff88"),
]
SWATCH = ["#00f0ff", "#39ff88", "#ffe14d", "#ff8a3d", "#ff3d8b", "#b388ff", "#ffffff", "#ff4d4d"]
DEFAULT = dict(type="classic", g=5, w=2, dot=False, col="#00f0ff", size=90, op=100, ol=1, ox=0, oy=0, mon=0, sc=False)

# ---------------------------------------------------------------- painter
def paint(cv, cx, cy, s):
    k = s["size"] / 100.0
    T = lambda x, y: (cx + (x - 50) * k, cy + (y - 50) * k)
    prims = body(s["type"], s["g"])
    if s["dot"] or s["type"] in ("dot", "dotring"):
        prims = prims + [O(max(1.2, s["w"] * .8), True)]
    for outline in (True, False):
        if outline and s["ol"] <= 0:
            continue
        col = "#000000" if outline else s["col"]
        grow = s["ol"] * 2 if outline else 0
        lw = max(1, round((s["w"] + grow) * k))
        for p in prims:
            if p[0] == "l":
                cv.create_line(*T(p[1], p[2]), *T(p[3], p[4]), fill=col, width=lw)
            elif p[0] == "o":
                _, r, fill, dx, dy = p
                x, y = T(50 + dx, 50 + dy)
                if fill:
                    rr = (r + (s["ol"] if outline else 0)) * k
                    cv.create_oval(x - rr, y - rr, x + rr, y + rr, fill=col, outline=col)
                else:
                    rr = r * k
                    cv.create_oval(x - rr, y - rr, x + rr, y + rr, outline=col, width=lw)
            elif p[0] == "p":
                co = [c for pt in p[1] for c in T(*pt)]
                if p[2]:
                    cv.create_polygon(co, outline=col, fill=col if p[3] else "", width=lw, joinstyle="miter")
                else:
                    cv.create_line(co, fill=col, width=lw, joinstyle="miter")
            elif p[0] == "a":
                rr = p[1] * k
                cv.create_arc(cx - rr, cy - rr, cx + rr, cy + rr, start=p[2], extent=p[3], style="arc", outline=col, width=lw)

# ---------------------------------------------------------------- overlay window
class Overlay:
    def __init__(self, root):
        self.w = tk.Toplevel(root)
        self.w.overrideredirect(True)
        self.w.configure(bg=KEY)
        self.w.attributes("-topmost", True)
        try:
            self.w.attributes("-transparentcolor", KEY)
        except tk.TclError:
            pass
        self.cv = tk.Canvas(self.w, bg=KEY, highlightthickness=0, bd=0)
        self.cv.pack()
        self.on = False
        self.w.withdraw()

    def _clickthrough(self):
        if not WIN:
            return
        try:
            u = ctypes.windll.user32
            self.w.update_idletasks()
            h = u.GetParent(self.w.winfo_id()) or self.w.winfo_id()
            st = u.GetWindowLongW(h, -20)
            u.SetWindowLongW(h, -20, st | 0x80000 | 0x20 | 0x80 | 0x08000000)  # layered, click-through, toolwindow, no-activate
            setp = getattr(u, "SetWindowLongPtrW", u.SetWindowLongW)
            setp(h, -8, 0)  # detach owner so minimizing the app doesn't hide the crosshair
        except Exception:
            pass

    def update(self, s):
        dim = int(s["size"] * 1.5) + 16
        mons = monitors() or [(0, 0, self.w.winfo_screenwidth(), self.w.winfo_screenheight())]
        l, t, sw, sh = mons[int(s.get("mon", 0)) % len(mons)]
        x, y = l + (sw - dim) // 2 + int(s["ox"]), t + (sh - dim) // 2 + int(s["oy"])
        self.w.geometry("%dx%d+%d+%d" % (dim, dim, x, y))
        self.cv.config(width=dim, height=dim)
        self.cv.delete("all")
        paint(self.cv, dim / 2, dim / 2, s)
        try:
            self.w.attributes("-alpha", int(s["op"]) / 100.0)
        except tk.TclError:
            pass

    def show(self, s):
        self.on = True
        self.update(s)
        self.w.deiconify()
        self._clickthrough()
        self.w.lift()

    def hide(self):
        self.on = False
        self.w.withdraw()

# ---------------------------------------------------------------- app
class App:
    def __init__(self):
        global U
        self.root = tk.Tk()
        self.root.withdraw()
        U = max(1.0, self.root.winfo_fpixels("1i") / 96.0)
        self.S = dict(DEFAULT)
        try:
            self.S.update(json.load(open(CFG)))
        except Exception:
            pass
        self.ov = Overlay(self.root)
        self.splash()

    # ---- intro
    def splash(self):
        sp = tk.Toplevel(self.root)
        sp.overrideredirect(True)
        sw, sh = sp.winfo_screenwidth(), sp.winfo_screenheight()
        sp.geometry("460x340+%d+%d" % ((sw - 460) // 2, (sh - 340) // 2))
        sp.configure(bg=BG)
        sp.attributes("-topmost", True)
        c = tk.Canvas(sp, width=460, height=340, bg=BG, highlightthickness=0)
        c.pack()
        n = {"i": 0}

        def step():
            i = n["i"]; n["i"] += 1
            c.delete("all")
            t = min(i / 28.0, 1.0)
            e = 1 - (1 - t) ** 3
            r = 130 - 84 * e
            c.create_oval(230 - r, 120 - r, 230 + r, 120 + r, outline=HOT, width=3)
            ln = 70 * e
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                c.create_line(230 + dx * (r + 18), 120 + dy * (r + 18), 230 + dx * (r + 18 - ln), 120 + dy * (r + 18 - ln), fill=ACC, width=4)
            if i > 26:
                c.create_oval(226, 116, 234, 124, fill=ACC, outline=ACC)
            if i > 30:
                c.create_text(230, 250, text="HAIRLINE", fill=TXT, font=("Segoe UI", 34, "bold"))
            if i > 40:
                c.create_text(230, 292, text="Pick a crosshair. Tune it. Put it on screen.", fill=MUT, font=("Segoe UI", 11))
            if i < 68:
                sp.after(30, step)
            else:
                sp.destroy()
                self.build()
        step()

    # ---- main window
    def build(self):
        r = self.root
        r.title("Hairline - Crosshair Studio")
        r.configure(bg=BG)
        r.geometry("%dx%d" % (min(px(1080), r.winfo_screenwidth() - 40), min(px(820), r.winfo_screenheight() - 80)))
        r.minsize(px(940), px(560))
        r.deiconify()
        r.protocol("WM_DELETE_WINDOW", self.quit)

        left = tk.Frame(r, bg=BG)
        left.pack(side="left", fill="both", expand=True, padx=(16, 8), pady=16)
        tk.Label(left, text="Choose a crosshair", bg=BG, fg=TXT, font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 8))
        holder = tk.Frame(left, bg=BG)
        holder.pack(fill="both", expand=True)
        gc = tk.Canvas(holder, bg=BG, highlightthickness=0)
        sb = tk.Scrollbar(holder, orient="vertical", command=gc.yview)
        gc.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        gc.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(gc, bg=BG)
        gc.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: gc.configure(scrollregion=gc.bbox("all")))
        r.bind_all("<MouseWheel>", lambda e: gc.yview_scroll(int(-e.delta / 120), "units"))

        self.thumbs = []
        for i, p in enumerate(PRESETS):
            f = tk.Frame(inner, bg=PANEL, highlightthickness=2, highlightbackground=LINE, cursor="hand2")
            f.grid(row=i // 4, column=i % 4, padx=6, pady=6)
            cv = tk.Canvas(f, width=px(104), height=px(84), bg="#201a47", highlightthickness=0)
            cv.pack(padx=6, pady=(6, 2))
            paint(cv, px(52), px(42), dict(type=p[1], g=p[2], w=p[3], dot=bool(p[4]), col=p[5], size=px(74), op=100, ol=1))
            lb = tk.Label(f, text=p[0], bg=PANEL, fg=TXT, font=("Segoe UI", 10, "bold"))
            lb.pack(pady=(0, 6))
            for wdg in (f, cv, lb):
                wdg.bind("<Button-1>", lambda e, p=p: self.pick(p))
            self.thumbs.append(f)

        side = tk.Frame(r, bg=PANEL, width=px(350), highlightthickness=1, highlightbackground=LINE)
        side.pack(side="right", fill="y", padx=(8, 16), pady=16)
        side.pack_propagate(False)
        tk.Label(side, text="Customize", bg=PANEL, fg=TXT, font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=16, pady=(14, 8))
        self.pv = tk.Canvas(side, width=px(316), height=px(130), bg="#1b2b52", highlightthickness=0)
        self.pv.pack(padx=16)

        self.sc = {}
        def slider(key, label, lo, hi, res):
            fr = tk.Frame(side, bg=PANEL)
            fr.pack(fill="x", padx=16)
            tk.Label(fr, text=label, bg=PANEL, fg=TXT, width=15, anchor="w", font=("Segoe UI", 9)).pack(side="left")
            sc = tk.Scale(fr, from_=lo, to=hi, resolution=res, orient="horizontal", bg=PANEL, fg=TXT, troughcolor=PANEL2,
                          highlightthickness=0, activebackground=ACC, bd=0, length=px(190), sliderlength=px(18),
                          command=lambda v, k=key: self.setv(k, float(v)))
            sc.set(self.S[key]); sc.pack(side="right")
            self.sc[key] = sc
        slider("size", "Size", 30, 300, 1)
        slider("w", "Thickness", 1, 8, .5)
        slider("g", "Gap", 0, 24, 1)
        slider("op", "Opacity", 20, 100, 1)
        slider("ol", "Outline", 0, 3, .5)
        slider("ox", "Move left / right", -500, 500, 1)
        slider("oy", "Move up / down", -400, 400, 1)

        row = tk.Frame(side, bg=PANEL)
        row.pack(padx=16, pady=8, anchor="w")
        for c in SWATCH:
            tk.Button(row, bg=c, activebackground=c, width=2, bd=0, relief="flat", cursor="hand2",
                      command=lambda c=c: self.setv("col", c)).pack(side="left", padx=2)
        tk.Button(row, text="Custom", bg=PANEL2, fg=TXT, bd=0, padx=8, command=self.custom).pack(side="left", padx=(8, 0))
        self.dv = tk.BooleanVar(value=bool(self.S["dot"]))
        tk.Checkbutton(side, text="Center dot", variable=self.dv, bg=PANEL, fg=TXT, selectcolor=PANEL2, activebackground=PANEL,
                       activeforeground=TXT, command=lambda: self.setv("dot", self.dv.get())).pack(anchor="w", padx=16)

        tk.Label(side, text="Show crosshair on", bg=PANEL, fg=TXT, font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=(6, 0))
        self.scr = tk.Frame(side, bg=PANEL)
        self.scr.pack(anchor="w", padx=16, pady=4)
        self.build_screens()
        self.btn = tk.Button(side, text="SHOW ON SCREEN", bg=HOT, fg="white", activebackground=HOT, bd=0, cursor="hand2",
                             font=("Segoe UI", 13, "bold"), pady=10, command=self.toggle)
        self.btn.pack(fill="x", padx=16, pady=(10, 4))
        self.st = tk.Label(side, text="F8 show / hide     F7 next screen     F9 quit", bg=PANEL, fg=MUT, font=("Segoe UI", 9))
        self.st.pack()
        tk.Button(side, text="Add Hairline to desktop", bg=PANEL2, fg=TXT, activebackground=LINE, activeforeground=TXT, bd=0,
                  cursor="hand2", pady=6, command=self.shortcut).pack(fill="x", padx=16, pady=(8, 10))

        self.f7 = self.f8 = self.f9 = False
        self.refresh()
        self.poll()
        if WIN and not self.S.get("sc"):
            r.after(700, self.ask_shortcut)

    # ---- behaviour
    def pick(self, p):
        self.S.update(type=p[1], g=p[2], w=p[3], dot=bool(p[4]), col=p[5])
        self.dv.set(bool(p[4]))
        for k in ("g", "w"):
            self.sc[k].set(self.S[k])
        self.refresh()

    def setv(self, k, v):
        self.S[k] = v
        self.refresh()

    def custom(self):
        c = colorchooser.askcolor(color=self.S["col"], title="Crosshair color")[1]
        if c:
            self.setv("col", c)

    def refresh(self):
        self.pv.delete("all")
        paint(self.pv, px(158), px(65), dict(self.S, size=min(self.S["size"], px(110))))
        for f, p in zip(self.thumbs, PRESETS):
            sel = (p[1] == self.S["type"] and p[5] == self.S["col"] and p[2] == self.S["g"] and p[3] == self.S["w"])
            f.configure(highlightbackground=ACC if sel else LINE)
        if self.ov.on:
            self.ov.update(self.S)
        try:
            json.dump(self.S, open(CFG, "w"))
        except Exception:
            pass

    def build_screens(self):
        for c in self.scr.winfo_children():
            c.destroy()
        mons = monitors() or [(0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())]
        if int(self.S["mon"]) >= len(mons):
            self.S["mon"] = 0
        for i, m in enumerate(mons):
            on = i == int(self.S["mon"])
            tk.Button(self.scr, text="Screen %d\n%dx%d" % (i + 1, m[2], m[3]), bg=ACC if on else PANEL2, fg="#000" if on else TXT,
                      activebackground=ACC, bd=0, padx=10, pady=4, cursor="hand2", font=("Segoe UI", 9, "bold"),
                      command=lambda i=i: self.set_mon(i)).pack(side="left", padx=(0, 6))

    def set_mon(self, i):
        self.S["mon"] = i
        self.build_screens()
        self.refresh()

    def ask_shortcut(self):
        self.S["sc"] = True
        self.refresh()
        if messagebox.askyesno("Hairline", "Add Hairline to your desktop and Start menu?", parent=self.root):
            self.shortcut()

    def shortcut(self):
        if not WIN:
            messagebox.showinfo("Hairline", "Desktop shortcuts are Windows only.", parent=self.root)
            return
        try:
            if getattr(sys, "frozen", False):
                home = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "Hairline")
                os.makedirs(home, exist_ok=True)
                target = os.path.join(home, "Hairline.exe")
                if os.path.abspath(sys.executable).lower() != target.lower():
                    shutil.copy2(sys.executable, target)
                args = ""
            else:
                target = sys.executable.replace("python.exe", "pythonw.exe")
                args = '"%s"' % os.path.abspath(__file__)
            q = lambda v: v.replace("'", "''")
            ps = ("$w=New-Object -ComObject WScript.Shell;"
                  "foreach($d in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){"
                  "$s=$w.CreateShortcut((Join-Path $d 'Hairline.lnk'));"
                  "$s.TargetPath='%s';$s.Arguments='%s';$s.WorkingDirectory='%s';$s.IconLocation='%s,0';$s.Save()}"
                  % (q(target), q(args), q(os.path.dirname(target)), q(target)))
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, creationflags=0x08000000)
            messagebox.showinfo("Hairline", "Done! Hairline is now on your desktop and in the Start menu.", parent=self.root)
        except Exception as e:
            messagebox.showerror("Hairline", "Couldn't create the shortcut:\n%s" % e, parent=self.root)

    def toggle(self):
        if self.ov.on:
            self.ov.hide()
            self.btn.configure(text="SHOW ON SCREEN", bg=HOT, activebackground=HOT)
            self.st.configure(text="Crosshair is OFF     F8 show / hide     F7 next screen")
        else:
            self.ov.show(self.S)
            self.btn.configure(text="TURN OFF CROSSHAIR", bg="#e5173f", activebackground="#e5173f")
            self.st.configure(text="Crosshair is ON     F8 hide     F7 next screen")

    def poll(self):
        if WIN:
            g = ctypes.windll.user32.GetAsyncKeyState
            d7, d8, d9 = bool(g(0x76) & 0x8000), bool(g(0x77) & 0x8000), bool(g(0x78) & 0x8000)
            if d7 and not self.f7:
                n = len(monitors()) or 1
                self.set_mon((int(self.S["mon"]) + 1) % n)
            if d8 and not self.f8:
                self.toggle()
            if d9 and not self.f9:
                self.quit(); return
            self.f7, self.f8, self.f9 = d7, d8, d9
        if self.ov.on:
            self.ov.w.attributes("-topmost", True)
        self.root.after(40, self.poll)

    def quit(self):
        try:
            json.dump(self.S, open(CFG, "w"))
        except Exception:
            pass
        self.root.destroy()

if __name__ == "__main__":
    App().root.mainloop()
