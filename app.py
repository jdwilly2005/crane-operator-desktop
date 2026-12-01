"""Crane Operator (desktop). Stage 1: first working version, Level 1.

Run with:  python app.py
The game rules are in the Game class (no Tkinter code), so validate.py can test them.
Units: feet (ft), pounds (lb), seconds (s).
"""
import csv
import json
import math
import os
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# ---------------------------------------------------------------- constants
R_MIN, R_MAX = 20.0, 150.0          # trolley radius limits (ft)
H_MIN, H_MAX = 0.0, 190.0           # hook height limits (ft)
V_TROLLEY, V_HOOK = 10.0, 15.0      # speeds (ft/s)
FINE = 0.25                         # Shift = 25% speed
START_R, START_H = 50.0, 190.0
SNAP = 3.0                          # pick-up and release tolerance (ft)
G = 32.2                            # gravity for falling loads (ft/s^2)
TIP_SECONDS = 3.0                   # length of the tip-over animation (s)
PTS_PLACED, PTS_SECOND, PEN_WARN, PEN_DROP = 100, 1, 25, 50

# Load chart: (table radius ft, capacity lb). Next larger radius rule.
TABLE = [(50, 20000), (75, 13000), (100, 9000), (125, 7000), (150, 5500)]


def table_row(r):
    """The row of the smallest table radius that is at least r."""
    for row in TABLE:
        if r <= row[0]:
            return row
    return TABLE[-1]


def capacity(r):
    return table_row(r)[1]


def reach_of(W):
    """Safe-reach overlay. For a load of W lb:
    green reach = largest table radius with capacity at least W / 0.90 (utilization under 90%),
    safe reach = largest table radius with capacity at least W (utilization up to 100%).
    0 ft if no table radius qualifies."""
    green = safe = 0
    for radius, cap in TABLE:
        if cap >= W:
            safe = radius
        if cap * 9 >= W * 10:
            green = radius
    return green, safe


# Level data: building (x0, x1 ft from the mast, height ft, floor spacing ft), time limit (s)
# and loads. Each load: weight (lb), size w x h (ft), start radius, target radius, target height (ft).
LEVELS = [
    {"time": 180, "building": {"x0": 70, "x1": 135, "height": 80, "spacing": 20}, "loads": [
        {"id": 1, "name": "Rebar bundle",    "w": 3000,  "wd": 8,  "ht": 2, "sr": 22, "tr": 80,  "th": 40, "color": "#8d6e63"},
        {"id": 2, "name": "Concrete bucket", "w": 8000,  "wd": 5,  "ht": 5, "sr": 31, "tr": 100, "th": 60, "color": "#d9822b"},
        {"id": 3, "name": "Steel beam",      "w": 12000, "wd": 20, "ht": 2, "sr": 58, "tr": 75,  "th": 80, "color": "#6d7f91"},
        {"id": 4, "name": "Precast panel",   "w": 6000,  "wd": 10, "ht": 8, "sr": 41, "tr": 125, "th": 40, "color": "#b9b3a7"},
    ]},
    {"time": 150, "building": {"x0": 70, "x1": 150, "height": 110, "spacing": 10}, "loads": [
        {"id": 1, "name": "Pipe bundle",   "w": 4500,  "wd": 12, "ht": 2, "sr": 24, "tr": 110, "th": 50,  "color": "#4f8f8b"},
        {"id": 2, "name": "Generator",     "w": 9000,  "wd": 6,  "ht": 5, "sr": 36, "tr": 90,  "th": 60,  "color": "#c0392b"},
        {"id": 3, "name": "Window pallet", "w": 2500,  "wd": 8,  "ht": 6, "sr": 46, "tr": 140, "th": 90,  "color": "#7fb3d5"},
        {"id": 4, "name": "Steel column",  "w": 11000, "wd": 14, "ht": 2, "sr": 61, "tr": 70,  "th": 100, "color": "#5d6d7e"},
    ]},
    {"time": 120, "building": {"x0": 72, "x1": 150, "height": 120, "spacing": 20}, "loads": [
        {"id": 1, "name": "HVAC unit",       "w": 13000, "wd": 6,  "ht": 6, "sr": 21, "tr": 75,  "th": 120, "color": "#8e9aa6"},
        {"id": 2, "name": "Concrete bucket", "w": 8000,  "wd": 5,  "ht": 5, "sr": 28, "tr": 100, "th": 40,  "color": "#d9822b"},
        {"id": 3, "name": "Precast panel",   "w": 6000,  "wd": 10, "ht": 8, "sr": 37, "tr": 125, "th": 80,  "color": "#b9b3a7"},
        {"id": 4, "name": "Curtain wall",    "w": 5000,  "wd": 5,  "ht": 8, "sr": 46, "tr": 150, "th": 100, "color": "#85c1e9"},
        {"id": 5, "name": "Steel beam",      "w": 12000, "wd": 20, "ht": 2, "sr": 60, "tr": 75,  "th": 100, "color": "#6d7f91"},
    ]},
]


FILE_ID, FILE_VERSION = "crane-operator-desktop", 1
LOAD_STATES = ("waiting", "hooked", "placed", "falling", "ground")


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


class Load:
    def __init__(self, d):
        self.id, self.name, self.w = d["id"], d["name"], d["w"]
        self.wd, self.ht = d["wd"], d["ht"]
        self.sr, self.tr, self.th, self.color = d["sr"], d["tr"], d["th"], d["color"]
        self.state = "waiting"       # waiting, hooked, placed, falling, ground
        self.cx = float(d["sr"])     # center radius (ft)
        self.bottom = 0.0            # bottom height (ft)
        self.warned = False
        self.drops = 0
        self.fall_t = 0.0
        self.b0 = 0.0
        self.surface = 0.0


class Game:
    """All game rules and state. No Tkinter in here."""

    def __init__(self, level=0):
        self.level = level
        self.level_scores = [None] * len(LEVELS)    # final score of each level won, kept across restarts
        self.reset()

    def set_level(self, i):
        self.level = i
        self.reset()

    def won_total(self):
        """(numbers of the levels won, total of their scores)"""
        won = [i + 1 for i, v in enumerate(self.level_scores) if v is not None]
        return won, sum(v for v in self.level_scores if v is not None)

    # ----- setup
    def reset(self):
        data = LEVELS[self.level]
        b = data["building"]
        self.bld = {"x0": b["x0"], "x1": b["x1"], "height": b["height"], "floors": []}
        f = b["spacing"]
        while f <= b["height"] + 0.001:
            self.bld["floors"].append(f)
            f += b["spacing"]
        self.loads = [Load(d) for d in data["loads"]]
        self.r, self.h = START_R, START_H
        self.mode = "title"          # title, running, paused, tipping, end
        self.time_limit = data["time"]
        self.time_left = float(self.time_limit)
        self.bonus = 0
        self.outcome = None          # win, tip, time
        self.tip_text = ""
        self.tip_t = 0.0
        self.last_fall = None        # (height ft, time s)
        self.events = []             # (text, kind) score messages for the UI
        self.warn_flash = False

    # ----- save and open (Feature A)
    def to_dict(self):
        """Everything needed to resume this game, as plain numbers and text."""
        return {
            "app": FILE_ID, "version": FILE_VERSION,
            "level": self.level + 1,
            "mode": self.mode if self.mode in ("title", "running", "paused") else "paused",
            "time_limit": self.time_limit, "time_left": self.time_left,
            "r": self.r, "h": self.h,
            "level_scores": list(self.level_scores),
            "last_fall": list(self.last_fall) if self.last_fall else None,
            "loads": [{"id": l.id, "state": l.state, "cx": l.cx, "bottom": l.bottom, "warned": l.warned,
                       "drops": l.drops, "fall_t": l.fall_t, "b0": l.b0, "surface": l.surface}
                      for l in self.loads],
        }

    @classmethod
    def from_dict(cls, d):
        """Build a game from saved data. Raises ValueError (with a plain message) if anything is wrong,
        so the caller can keep the current game."""
        def bad(msg):
            raise ValueError(msg)
        if not isinstance(d, dict) or d.get("app") != FILE_ID:
            bad("This is not a Crane Operator game file.")
        if d.get("version") != FILE_VERSION:
            bad("This game file has a version (%s) that this app does not read." % d.get("version"))
        lv = d.get("level")
        if not _is_int(lv) or not 1 <= lv <= len(LEVELS):
            bad("The level in the file is not between 1 and %d." % len(LEVELS))
        g = cls(lv - 1)
        tl = d.get("time_limit")
        if not _is_int(tl) or not 60 <= tl <= 600:
            bad("The time limit in the file is not between 60 and 600 s.")
        tt = d.get("time_left")
        if not _is_num(tt) or not 0 < tt <= tl:
            bad("The time left in the file is not between 0 and the time limit.")
        r, h = d.get("r"), d.get("h")
        if not _is_num(r) or not R_MIN <= r <= R_MAX:
            bad("The trolley radius in the file is not between 20 and 150 ft.")
        if not _is_num(h) or not H_MIN <= h <= H_MAX:
            bad("The hook height in the file is not between 0 and 190 ft.")
        scores = d.get("level_scores")
        if (not isinstance(scores, list) or len(scores) != len(LEVELS)
                or not all(v is None or (_is_int(v) and v >= 0) for v in scores)):
            bad("The level scores in the file are not valid.")
        mode = d.get("mode")
        if mode not in ("title", "running", "paused"):
            bad("The game mode in the file is not valid.")
        lf = d.get("last_fall")
        if lf is not None and not (isinstance(lf, list) and len(lf) == 2 and all(_is_num(x) and x >= 0 for x in lf)):
            bad("The last fall in the file is not valid.")
        saved = d.get("loads")
        if not isinstance(saved, list) or len(saved) != len(g.loads):
            bad("The file does not have the %d loads of level %d." % (len(g.loads), lv))
        hooked = 0
        for l, sv in zip(g.loads, saved):
            if not isinstance(sv, dict) or sv.get("id") != l.id:
                bad("The loads in the file do not match level %d." % lv)
            st = sv.get("state")
            if st not in LOAD_STATES:
                bad("Load %d has an unknown state." % l.id)
            nums = [sv.get(k) for k in ("cx", "bottom", "fall_t", "b0", "surface")]
            if not all(_is_num(x) for x in nums) or not _is_int(sv.get("drops")) or sv["drops"] < 0 \
                    or not isinstance(sv.get("warned"), bool):
                bad("Load %d has values that are not valid." % l.id)
            if not (0 <= sv["cx"] <= 200 and 0 <= sv["bottom"] <= H_MAX and sv["fall_t"] >= 0 and sv["b0"] >= sv["surface"] >= 0):
                bad("Load %d has a position that is not valid." % l.id)
            l.state, l.warned, l.drops = st, sv["warned"], sv["drops"]
            l.cx, l.bottom, l.fall_t, l.b0, l.surface = (float(x) for x in nums)
            if st == "waiting":
                l.cx, l.bottom = float(l.sr), 0.0
            elif st == "placed":
                l.cx, l.bottom = float(l.tr), float(l.th)
            elif st == "hooked":
                hooked += 1
                if h - l.ht < 0:
                    bad("The hook is too low for the load on it.")
                l.cx, l.bottom = float(r), float(h) - l.ht
        if hooked > 1:
            bad("More than one load is on the hook.")
        g.time_limit, g.time_left, g.r, g.h = tl, float(tt), float(r), float(h)
        g.level_scores = list(scores)
        g.last_fall = tuple(float(x) for x in lf) if lf else None
        g.mode = "title" if mode == "title" else "paused"      # a saved game resumes paused
        return g

    def set_time_limit(self, s):
        self.time_limit = int(s)
        if self.mode == "title":
            self.time_left = float(s)

    def start(self):
        self.time_left = float(self.time_limit)
        self.mode = "running"

    # ----- queries
    def hooked(self):
        for l in self.loads:
            if l.state == "hooked":
                return l
        return None

    def surface_below(self, cx, bottom):
        """Highest surface a released load lands on: the ground or a building floor."""
        best = 0.0
        if self.bld["x0"] <= cx <= self.bld["x1"]:
            for f in self.bld["floors"]:
                if f <= bottom + 0.001 and f > best:
                    best = f
        return best

    def floor_h(self):
        """Lowest the hook can go: the ground, or the top of a load it rests on."""
        hk = self.hooked()
        if hk:
            return hk.ht
        f = H_MIN
        for l in self.loads:
            if abs(self.r - l.cx) <= l.wd / 2:
                f = max(f, l.bottom + l.ht)
        return f

    def status(self):
        hk = self.hooked()
        W = hk.w if hk else 0
        tr, cap = table_row(self.r)
        tip = W > cap
        warn = (not tip) and W * 10 >= cap * 9
        return {"hk": hk, "W": W, "table_r": tr, "cap": cap, "u": W / cap, "tip": tip,
                "warn": warn, "cls": "bad" if tip else ("warn" if warn else "ok")}

    def counts(self):
        placed = sum(1 for l in self.loads if l.state == "placed")
        warns = sum(1 for l in self.loads if l.warned)
        drops = sum(l.drops for l in self.loads)
        return placed, warns, drops

    def score(self):
        placed, warns, drops = self.counts()
        return max(0, placed * PTS_PLACED + self.bonus - warns * PEN_WARN - drops * PEN_DROP)

    # ----- actions
    def after_move(self):
        """Call after anything changes the radius, hook height or load on the hook."""
        self.h = min(H_MAX, max(max(H_MIN, self.floor_h()), self.h))
        hk = self.hooked()
        if hk:
            hk.cx = self.r
            hk.bottom = self.h - hk.ht
        st = self.status()
        self.warn_flash = False
        if self.mode == "running" and st["hk"]:
            if st["warn"] and not st["hk"].warned:
                st["hk"].warned = True
                self.events.append(("-%d points: warning at 90%% of capacity" % PEN_WARN, "neg"))
            if st["tip"]:
                self.start_tip(st)

    def start_tip(self, st):
        self.tip_text = "%s, %s lb at %.1f ft: %.1f%% of the %s lb capacity." % (
            st["hk"].name, format(st["W"], ","), self.r, st["u"] * 100, format(st["cap"], ","))
        self.tip_t = 0.0
        self.mode = "tipping"

    def grab(self):
        if self.mode != "running":
            return
        if self.hooked():
            self.release()
        else:
            self.pick_up()

    def pick_up(self):
        best, best_d = None, float("inf")
        for l in self.loads:
            if l.state in ("placed", "hooked", "falling"):
                continue
            dx = abs(self.r - l.cx)
            dy = abs(self.h - (l.bottom + l.ht))
            if dx <= SNAP and dy <= SNAP:
                d = math.hypot(dx, dy)
                if d < best_d:
                    best, best_d = l, d
        if not best:
            return                    # nothing in range: do nothing
        best.state = "hooked"
        self.after_move()             # checks for the warning and the tip-over at pick-up

    def release(self):
        l = self.hooked()
        bottom = self.h - l.ht
        occupied = any(o.state == "placed" and o is not l and o.tr == l.tr and o.th == l.th for o in self.loads)
        on_target = (not occupied and abs(self.r - l.tr) <= SNAP
                     and 0 <= (bottom - l.th) <= SNAP)
        if on_target:
            l.state, l.cx, l.bottom = "placed", float(l.tr), float(l.th)
            self.events.append(("+%d points: %s placed" % (PTS_PLACED, l.name), "pos"))
        else:
            l.state, l.cx, l.b0, l.bottom, l.fall_t = "falling", self.r, bottom, bottom, 0.0
            l.surface = self.surface_below(self.r, bottom)
            l.drops += 1
            self.events.append(("-%d points: %s released off target" % (PEN_DROP, l.name), "neg"))
        self.after_move()
        if self.counts()[0] == len(self.loads):
            self.end_game("win")

    def set_radius(self, v):
        self.r = min(R_MAX, max(R_MIN, float(v)))
        self.after_move()

    def fall(self, dt):
        for l in self.loads:
            if l.state != "falling":
                continue
            H = l.b0 - l.surface
            l.fall_t += dt
            drop = 0.5 * G * l.fall_t ** 2
            if drop >= H:
                l.bottom, l.state = l.surface, "ground"
                self.last_fall = (H, l.fall_t)
            else:
                l.bottom = l.b0 - drop

    def end_game(self, outcome):
        self.outcome = outcome
        self.bonus = int(math.floor(self.time_left)) * PTS_SECOND if outcome == "win" else 0
        if outcome == "win":
            self.level_scores[self.level] = self.score()
        self.mode = "end"

    def toggle_pause(self):
        if self.mode == "running":
            self.mode = "paused"
        elif self.mode == "paused":
            self.mode = "running"

    # ----- time step
    def update(self, dt, held, shift):
        """Advance by dt seconds. held: set of 'in', 'out', 'up', 'down'."""
        if self.mode == "running" and dt > 0:
            self.time_left -= dt
            if self.time_left <= 0:
                self.time_left = 0.0
                self.end_game("time")
                return
            s = FINE if shift else 1.0
            dx = (1 if "out" in held else 0) - (1 if "in" in held else 0)    # opposite keys cancel
            dy = (1 if "up" in held else 0) - (1 if "down" in held else 0)
            self.fall(dt)
            if dx or dy:
                self.r = min(R_MAX, max(R_MIN, self.r + dx * V_TROLLEY * s * dt))
                self.h = min(H_MAX, max(H_MIN, self.h + dy * V_HOOK * s * dt))
                self.after_move()
        elif self.mode == "tipping":
            self.tip_t += dt
            if self.tip_t >= TIP_SECONDS:
                self.end_game("tip")


def save_game(game, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(game.to_dict(), f, indent=2)


def load_game(path):
    """Read a saved game. Raises ValueError (bad file) or OSError (cannot read)."""
    with open(path, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except ValueError:
            raise ValueError("This file is not a Crane Operator game file (it is not valid JSON).")
    return Game.from_dict(data)


# ---- Feature B: export results to CSV
OUTCOME_TEXT = {"win": "win", "tip": "tipped", "time": "time up", None: "in progress"}
CSV_HEADER = ["Level", "Outcome", "Time limit (s)", "Time left (s)", "Load", "Weight (lb)",
              "Target radius (ft)", "Target height (ft)", "Status", "Warned (yes/no)",
              "Off-target releases (this load)", "Loads placed (total)", "Warnings (total)",
              "Off-target releases (total)", "Final score (points)"]


def results_rows(game):
    """The header and one row per load. The game totals are repeated on every row."""
    placed, warns, drops = game.counts()
    rows = []
    for l in game.loads:
        rows.append([game.level + 1, OUTCOME_TEXT[game.outcome], game.time_limit, "%.1f" % game.time_left,
                     l.name, l.w, l.tr, l.th, LOAD_STATUS[l.state], "yes" if l.warned else "no", l.drops,
                     placed, warns, drops, game.score()])
    return CSV_HEADER, rows


def export_results(game, path):
    header, rows = results_rows(game)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


# ---------------------------------------------------------------- colors
SKY, GROUND = "#cfe8fb", "#8a8f94"
CRANE, CRANE_DARK = "#f2b705", "#b88700"
BLDG_FILL, BLDG_LINE = "#b9bfc4", "#6b747c"
ACCENT, TEXT, MUTED = "#e8590c", "#1d2733", "#5a6877"
OK, WARN, BAD = "#1b7f3b", "#b45309", "#c92a2a"
OK_BG, WARN_BG, BAD_BG = "#dff3e4", "#fdecc8", "#fbdcdc"
CLS_FG = {"ok": OK, "warn": WARN, "bad": BAD}
CLS_BG = {"ok": OK_BG, "warn": WARN_BG, "bad": BAD_BG}
LOAD_STATUS = {"waiting": "Waiting", "hooked": "On hook", "placed": "Placed",
               "falling": "Falling", "ground": "Dropped"}
KEYMAP = {"Left": "in", "a": "in", "A": "in", "Right": "out", "d": "out", "D": "out",
          "Up": "up", "w": "up", "W": "up", "Down": "down", "s": "down", "S": "down"}
FONT = ("Helvetica", 12)
FONT_B = ("Helvetica", 12, "bold")
FONT_BIG = ("Helvetica", 18, "bold")


def num(x, d=0):
    return format(x, ",.%df" % d)


def clock(sec):
    sec = int(math.ceil(sec))
    return "%d:%02d" % (sec // 60, sec % 60)


# ---------------------------------------------------------------- user interface
class App:
    def __init__(self, root):
        self.root = root
        root.title("Crane Operator")
        root.geometry("1200x760")
        root.minsize(900, 600)
        self.game = Game(0)
        self.held = set()
        self.shift = False
        self.last = None
        self.toasts = []              # (text, kind, expiry time)
        self.jobs_cache = None
        self.shown_mode = "title"
        self.build_menu()
        self.build_top()
        self.build_body()
        self.build_overlays()
        root.bind_all("<KeyPress>", self.on_key_down)
        root.bind_all("<KeyRelease>", self.on_key_up)
        root.bind("<FocusOut>", self.on_focus_out)
        self.sync_overlays()
        self.tick()

    # ----- layout
    def build_menu(self):
        menubar = tk.Menu(self.root)
        fm = tk.Menu(menubar, tearoff=0)
        fm.add_command(label="Save game...", accelerator="Ctrl+S", command=self.save_game)
        fm.add_command(label="Open game...", accelerator="Ctrl+O", command=self.open_game)
        fm.add_command(label="Export results to CSV...", command=self.export_results)
        fm.add_separator()
        fm.add_command(label="Quit", command=self.root.destroy)
        menubar.add_cascade(label="File", menu=fm)
        self.root.config(menu=menubar)
        mods = ["Control"] + (["Command"] if sys.platform == "darwin" else [])
        for mod in mods:
            self.root.bind_all("<%s-s>" % mod, lambda e: self.save_game())
            self.root.bind_all("<%s-o>" % mod, lambda e: self.open_game())

    def build_top(self):
        bar = tk.Frame(self.root, bg="#ffffff", highlightthickness=1, highlightbackground="#cfd8e1")
        bar.grid(row=0, column=0, columnspan=2, sticky="ew")
        tk.Label(bar, text="Crane Operator", font=FONT_BIG, bg="#ffffff").pack(side="left", padx=14, pady=8)
        self.btn_restart = tk.Button(bar, text="Restart", font=FONT, takefocus=0, command=self.restart)
        self.btn_restart.pack(side="right", padx=(4, 14), pady=8)
        self.btn_pause = tk.Button(bar, text="Pause (P)", font=FONT, takefocus=0, command=self.toggle_pause)
        self.btn_pause.pack(side="right", padx=4, pady=8)
        self.v_score, self.v_time, self.v_level = tk.StringVar(), tk.StringVar(), tk.StringVar()
        for label, var in (("Score (points)", self.v_score), ("Time left", self.v_time), ("Level", self.v_level)):
            f = tk.Frame(bar, bg="#ffffff")
            f.pack(side="right", padx=14)
            tk.Label(f, text=label.upper(), font=("Helvetica", 10), fg=MUTED, bg="#ffffff").pack(anchor="w")
            tk.Label(f, textvariable=var, font=FONT_BIG, bg="#ffffff").pack(anchor="w")

    def build_body(self):
        r = self.root
        r.rowconfigure(1, weight=1)
        r.columnconfigure(0, weight=1)
        self.scene = tk.Canvas(r, bg=SKY, highlightthickness=0, width=760, height=620)
        self.scene.grid(row=1, column=0, sticky="nsew", padx=(12, 6), pady=12)
        # The right column is scrollable, so "Show details" never falls off the bottom of the window
        holder = tk.Frame(r)
        holder.grid(row=1, column=1, sticky="ns", padx=(6, 12), pady=12)
        self.side_canvas = tk.Canvas(holder, highlightthickness=0, width=380)
        bar = ttk.Scrollbar(holder, orient="vertical", command=self.side_canvas.yview)
        self.side_canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.side_canvas.pack(side="left", fill="y", expand=True)
        side = tk.Frame(self.side_canvas)
        self.side_canvas.create_window((0, 0), window=side, anchor="nw")
        side.bind("<Configure>", self.on_side_resize)
        self.side_inner = side
        self.root.bind_all("<MouseWheel>", self.on_wheel)

        # readouts
        ro = tk.LabelFrame(side, text="Readouts", font=FONT_B, padx=8, pady=4)
        ro.pack(fill="x")
        self.rv = {}
        for i, (key, label) in enumerate((("radius", "Radius"), ("hook", "Hook height"), ("load", "Load on hook"),
                                          ("cap", "Capacity at this radius"), ("util", "Utilization"))):
            tk.Label(ro, text=label, font=FONT, fg=MUTED).grid(row=i, column=0, sticky="w")
            self.rv[key] = tk.Label(ro, text="", font=FONT_B, anchor="e")
            self.rv[key].grid(row=i, column=1, sticky="e", padx=(16, 0))
        ro.columnconfigure(1, weight=1)
        self.rv_status = tk.Label(ro, text="", font=("Helvetica", 11), fg=MUTED, anchor="e")
        self.rv_status.grid(row=5, column=0, columnspan=2, sticky="e")

        # load chart plot
        ch = tk.LabelFrame(side, text="Load chart", font=FONT_B, padx=4, pady=4)
        ch.pack(fill="x", pady=8)
        self.chart = tk.Canvas(ch, width=360, height=215, bg="#ffffff", highlightthickness=0)
        self.chart.pack()
        tk.Label(ch, text="Dashed: 90% of capacity. Dotted: safe reach of the load on the hook.",
                 font=("Helvetica", 10), fg=MUTED, wraplength=350, justify="left").pack(anchor="w")
        self.draw_chart_static()

        # job list
        jl = tk.LabelFrame(side, text="Job list", font=FONT_B, padx=4, pady=4)
        jl.pack(fill="x")
        style = ttk.Style()
        style.configure("Treeview", font=("Helvetica", 11), rowheight=24)
        style.configure("Treeview.Heading", font=("Helvetica", 11, "bold"))
        cols = ("n", "load", "w", "t", "s")
        self.tree = ttk.Treeview(jl, columns=cols, show="headings", height=5, selectmode="none", takefocus=0)
        for c, t, wdt, anc in (("n", "#", 26, "center"), ("load", "Load", 130, "w"), ("w", "Weight (lb)", 90, "e"),
                               ("t", "Target (out, high ft)", 130, "center"), ("s", "Status", 70, "w")):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=wdt, anchor=anc, stretch=True)
        self.tree.pack(fill="x")

        # details panel (closed by default)
        self.show_details = tk.BooleanVar(value=False)
        tk.Checkbutton(side, text="Show details", font=FONT_B, variable=self.show_details, takefocus=0,
                       command=self.toggle_details).pack(anchor="w", pady=(8, 0))
        self.details = tk.Frame(side)
        self.dv = {}
        for i, (key, label) in enumerate((("r", "Exact radius (ft)"), ("tab", "Table radius used (ft)"),
                                          ("cap", "Capacity (lb)"), ("load", "Load (lb)"),
                                          ("util", "Utilization (%)"), ("green", "Green reach, under 90% (ft)"),
                                          ("safe", "Safe reach, up to 100% (ft)"), ("fh", "Last fall height (ft)"),
                                          ("ft", "Last fall time (s)"))):
            tk.Label(self.details, text=label, font=("Helvetica", 11)).grid(row=i, column=0, sticky="w")
            self.dv[key] = tk.Label(self.details, text="", font=("Helvetica", 11, "bold"), anchor="e")
            self.dv[key].grid(row=i, column=1, sticky="e", padx=(16, 0))
        self.details.columnconfigure(1, weight=1)
        tk.Label(self.details, text="Set trolley radius (ft)", font=("Helvetica", 11)).grid(row=9, column=0, sticky="w")
        self.set_r = tk.StringVar(value="50.0")
        self.set_entry = tk.Entry(self.details, textvariable=self.set_r, width=8, justify="right", font=("Helvetica", 11))
        self.set_entry.grid(row=9, column=1, sticky="e")
        self.set_entry.bind("<Return>", self.apply_set_radius)
        tk.Label(self.details, text="Testing aid for validation: moves the trolley to an exact radius (20 to 150 ft).",
                 font=("Helvetica", 10), fg=MUTED, wraplength=340, justify="left").grid(row=10, column=0, columnspan=2, sticky="w")

    def on_side_resize(self, _e=None):
        c = self.side_canvas
        c.configure(scrollregion=c.bbox("all"), width=self.side_inner.winfo_reqwidth())

    def on_wheel(self, e):
        step = -int(e.delta / 120) if abs(e.delta) >= 120 else (-1 if e.delta > 0 else 1)
        self.side_canvas.yview_scroll(step, "units")

    def toggle_details(self):
        if self.show_details.get():
            self.details.pack(fill="x")
            self.root.update_idletasks()
            self.side_canvas.yview_moveto(1.0)       # show the new rows
        else:
            self.details.pack_forget()
            self.root.update_idletasks()
            self.side_canvas.yview_moveto(0.0)

    def build_overlays(self):
        def card(parent_title):
            f = tk.Frame(self.scene, bg="#ffffff", highlightthickness=2, highlightbackground="#cfd8e1", padx=20, pady=16)
            tk.Label(f, text=parent_title, font=FONT_BIG, bg="#ffffff").pack(anchor="w")
            return f
        # title card
        self.ov_title = card("Crane Operator")
        tk.Label(self.ov_title, bg="#ffffff", font=FONT, justify="left", wraplength=420,
                 text="Move the numbered loads from the staging area to their targets on the building before time "
                      "runs out. Stay under the load chart or the crane tips over.").pack(anchor="w", pady=(6, 8))
        for k, t in (("Left / Right  or  A / D", "Trolley in / out"), ("Up / Down  or  W / S", "Hook up / down"),
                     ("Shift", "Fine control (slow)"), ("Space", "Grab / release the load"), ("P", "Pause")):
            row = tk.Frame(self.ov_title, bg="#ffffff")
            row.pack(anchor="w")
            tk.Label(row, text=k, font=("Courier", 12, "bold"), bg="#ffffff", width=22, anchor="w").pack(side="left")
            tk.Label(row, text=t, font=FONT, bg="#ffffff").pack(side="left")
        lvl = tk.Frame(self.ov_title, bg="#ffffff")
        lvl.pack(anchor="w", pady=(10, 0))
        tk.Label(lvl, text="Level", font=FONT, bg="#ffffff").pack(side="left")
        self.level_var = tk.StringVar(value="Level 1")
        self.level_box = ttk.Combobox(lvl, textvariable=self.level_var, state="readonly", width=8, font=FONT,
                                      values=["Level %d" % (i + 1) for i in range(len(LEVELS))])
        self.level_box.pack(side="left", padx=8)
        self.level_box.bind("<<ComboboxSelected>>", self.on_level)
        lim = tk.Frame(self.ov_title, bg="#ffffff")
        lim.pack(anchor="w", pady=10)
        tk.Label(lim, text="Time limit (s)", font=FONT, bg="#ffffff").pack(side="left")
        self.limit_var = tk.StringVar(value=str(self.game.time_limit))
        self.limit_box = ttk.Combobox(lim, textvariable=self.limit_var, state="readonly", width=6, font=FONT,
                                      values=("60", "120", "150", "180", "240", "300", "600"))
        self.limit_box.pack(side="left", padx=8)
        self.limit_box.bind("<<ComboboxSelected>>", self.on_limit)
        tk.Button(self.ov_title, text="Start", font=FONT_B, bg=ACCENT, fg="#ffffff", activebackground=ACCENT,
                  takefocus=0, command=self.start).pack(anchor="w")
        # paused card
        self.ov_pause = card("Paused")
        tk.Label(self.ov_pause, text="Press P or Resume to continue.", font=FONT, bg="#ffffff").pack(anchor="w", pady=6)
        tk.Button(self.ov_pause, text="Resume", font=FONT_B, takefocus=0, command=self.toggle_pause).pack(anchor="w")
        # end card
        self.ov_end = card("")
        self.end_title = self.ov_end.winfo_children()[0]
        self.end_msg = tk.Label(self.ov_end, text="", font=FONT, bg="#ffffff", wraplength=420, justify="left")
        self.end_msg.pack(anchor="w", pady=6)
        self.end_table = tk.Frame(self.ov_end, bg="#ffffff")
        self.end_table.pack(fill="x", pady=6)
        btns = tk.Frame(self.ov_end, bg="#ffffff")
        btns.pack(anchor="w")
        self.btn_next = tk.Button(btns, text="Next level", font=FONT_B, bg=ACCENT, fg="#ffffff",
                                  activebackground=ACCENT, takefocus=0, command=self.next_level)
        tk.Button(btns, text="Restart", font=FONT_B, takefocus=0, command=self.restart).pack(side="right", padx=(8, 0))
        tk.Button(btns, text="Export results", font=FONT_B, takefocus=0, command=self.export_results).pack(side="right")
        self.btn_next.pack(side="right")

    def sync_overlays(self):
        m = self.shown_mode = self.game.mode
        for name, frame in (("title", self.ov_title), ("paused", self.ov_pause), ("end", self.ov_end)):
            if m == name:
                frame.place(relx=0.5, rely=0.5, anchor="center")
                frame.lift()
            else:
                frame.place_forget()
        self.btn_pause.config(text="Resume (P)" if m == "paused" else "Pause (P)")

    # ----- actions
    def start(self):
        self.root.focus_set()
        self.game.start()
        self.sync_overlays()

    def restart(self):
        self.root.focus_set()
        self.held.clear()
        self.game.reset()
        self.show_level()

    def show_level(self):
        self.toasts = []
        self.held.clear()
        self.level_var.set("Level %d" % (self.game.level + 1))
        self.limit_var.set(str(self.game.time_limit))
        self.sync_overlays()

    def on_level(self, _e=None):
        self.game.set_level(int(self.level_var.get().split()[1]) - 1)
        self.show_level()
        self.root.focus_set()

    def next_level(self):
        self.root.focus_set()
        self.game.set_level(self.game.level + 1)
        self.show_level()

    def save_game(self):
        g = self.game
        if g.mode in ("tipping", "end"):
            messagebox.showinfo("Save game", "This game is over, so there is nothing to save. "
                                "Restart, or open a saved game.")
            return
        if g.mode == "running":
            self.toggle_pause()
        path = filedialog.asksaveasfilename(title="Save game", defaultextension=".json",
                                            initialfile="crane-operator-save.json",
                                            filetypes=[("Crane Operator game", "*.json"), ("All files", "*.*")])
        if not path:
            return
        try:
            save_game(g, path)
        except OSError as ex:
            messagebox.showerror("Save game", "The game could not be saved.\n\n%s" % ex)
            return
        messagebox.showinfo("Save game", "Game saved to %s." % os.path.basename(path))

    def export_results(self):
        g = self.game
        if g.mode == "tipping":
            messagebox.showinfo("Export results", "The crane is tipping over. Export again when the end screen appears.")
            return
        if g.mode == "running":
            self.toggle_pause()
        path = filedialog.asksaveasfilename(title="Export results to CSV", defaultextension=".csv",
                                            initialfile="crane-operator-results.csv",
                                            filetypes=[("CSV file", "*.csv"), ("All files", "*.*")])
        if not path:
            return
        try:
            export_results(g, path)
        except OSError as ex:
            messagebox.showerror("Export results", "The results could not be exported.\n\n%s" % ex)
            return
        messagebox.showinfo("Export results", "Results saved to %s (%d loads)." % (os.path.basename(path), len(g.loads)))

    def open_game(self):
        if self.game.mode == "running":
            self.toggle_pause()
        path = filedialog.askopenfilename(title="Open game", filetypes=[("Crane Operator game", "*.json"), ("All files", "*.*")])
        if not path:
            return
        try:
            new = load_game(path)
        except (OSError, ValueError) as ex:
            messagebox.showerror("Open game", "The game could not be opened. Your current game is unchanged.\n\n%s" % ex)
            return
        self.game = new
        self.jobs_cache = None
        self.show_level()
        self.toasts.append(("Game opened: %s" % os.path.basename(path), "pos", time.perf_counter() + 2.8))

    def toggle_pause(self):
        self.root.focus_set()
        self.game.toggle_pause()
        self.held.clear()
        self.sync_overlays()

    def on_limit(self, _e=None):
        self.game.set_time_limit(self.limit_var.get())
        self.root.focus_set()

    def apply_set_radius(self, _e=None):
        try:
            self.game.set_radius(float(self.set_r.get()))
        except ValueError:
            pass
        self.root.focus_set()
        self.after_game_change()

    def after_game_change(self):
        if self.game.mode == "tipping":
            self.held.clear()
            self.sync_overlays()

    # ----- keyboard
    def typing(self):
        try:
            w = self.root.focus_get()
        except KeyError:
            return True
        return isinstance(w, (tk.Entry, ttk.Combobox))

    def on_key_down(self, e):
        if e.keysym in ("Shift_L", "Shift_R"):
            self.shift = True
            return
        if self.typing():
            return
        if e.state & 0x4 or (sys.platform == "darwin" and e.state & 0x8):
            return                              # Ctrl+S, Ctrl+O and similar are menu shortcuts, not crane keys
        m = self.game.mode
        act = KEYMAP.get(e.keysym)
        if act:
            if m == "running":
                self.held.add(act)
        elif e.keysym == "space":
            self.game.grab()
            self.after_game_change()
        elif e.keysym in ("p", "P"):
            self.toggle_pause()

    def on_key_up(self, e):
        if e.keysym in ("Shift_L", "Shift_R"):
            self.shift = False
            return
        act = KEYMAP.get(e.keysym)
        if act:
            self.held.discard(act)

    def on_focus_out(self, _e):
        # Pause if the whole window lost focus, so nothing jumps on return
        def check():
            if self.root.focus_displayof() is None and self.game.mode == "running":
                self.toggle_pause()
        self.root.after(80, check)

    # ----- main loop
    def tick(self):
        now = time.perf_counter()
        dt = 0.0 if self.last is None else min(now - self.last, 0.1)
        self.last = now
        g = self.game
        g.update(dt, self.held, self.shift)
        if g.mode != self.shown_mode:       # the mode can also change from a key press (win, tip-over)
            self.held.clear()
            if g.mode == "end":
                self.fill_end()
            self.sync_overlays()
        for text, kind in g.events:
            self.toasts.append((text, kind, now + 2.8))
        g.events = []
        self.toasts = [t for t in self.toasts if t[2] > now]
        self.draw()
        self.root.after(20, self.tick)

    # ----- end screen
    def fill_end(self):
        g = self.game
        placed, warns, drops = g.counts()
        o = g.outcome
        if o == "win":
            self.end_title.config(text="All loads placed. You win!", fg=TEXT)
            self.end_msg.config(text="")
        elif o == "tip":
            self.end_title.config(text="Crane tipped over", fg=BAD)
            self.end_msg.config(text=g.tip_text)
        else:
            self.end_title.config(text="Time is up", fg=BAD)
            self.end_msg.config(text="%d of %d loads placed." % (placed, len(g.loads)))
        bonus_label = ("%d s left x %d point" % (math.floor(g.time_left), PTS_SECOND)) if o == "win" else "win only"
        rows = [
            ("Loads placed (%d x %d points)" % (placed, PTS_PLACED), "+%s points" % num(placed * PTS_PLACED)),
            ("Time bonus (%s)" % bonus_label, "+%s points" % num(g.bonus)),
            ("Warning penalties (%d x %d points)" % (warns, PEN_WARN), ("-" if warns else "") + "%s points" % num(warns * PEN_WARN)),
            ("Off-target releases (%d x %d points)" % (drops, PEN_DROP), ("-" if drops else "") + "%s points" % num(drops * PEN_DROP)),
            ("Final score", "%s points" % num(g.score())),
        ]
        won, total = g.won_total()
        if won:
            rows.append(("Total across levels won (level%s %s)" % ("s" if len(won) > 1 else "", ", ".join(map(str, won))),
                         "%s points" % num(total)))
        if o == "win" and g.level < len(LEVELS) - 1:
            self.btn_next.pack(side="right")
        else:
            self.btn_next.pack_forget()
        if o == "win" and g.level == len(LEVELS) - 1:
            self.end_msg.config(text="You finished every level.")
        for w in self.end_table.winfo_children():
            w.destroy()
        for i, (a, b) in enumerate(rows):
            f = FONT_B if rows[i][0] == "Final score" or rows[i][0].startswith("Total") else FONT
            tk.Label(self.end_table, text=a, font=f, bg="#ffffff", anchor="w").grid(row=i, column=0, sticky="w")
            tk.Label(self.end_table, text=b, font=f, bg="#ffffff", anchor="e").grid(row=i, column=1, sticky="e", padx=(20, 0))
        self.end_table.columnconfigure(0, weight=1)

    # ----- drawing: scene (1 unit = 1 ft; x from -50 to 170, y = 215 - height)
    def draw(self):
        g = self.game
        st = g.status()
        c = self.scene
        c.delete("all")
        W, H = max(c.winfo_width(), 200), max(c.winfo_height(), 200)
        s = min(W / 220.0, H / 230.0)
        ox, oy = (W - 220 * s) / 2 + 50 * s, (H - 230 * s) / 2

        def X(x): return ox + x * s
        def Y(y): return oy + y * s

        c.create_rectangle(0, 0, W, Y(215), fill=SKY, outline="")
        c.create_rectangle(0, Y(215), W, H, fill=GROUND, outline="")

        # building
        b = g.bld
        top = 215 - b["height"]
        c.create_rectangle(X(b["x0"]), Y(top), X(b["x1"]), Y(215), fill=BLDG_FILL, outline="")
        for f in b["floors"]:
            c.create_rectangle(X(b["x0"]), Y(215 - f), X(b["x1"]), Y(215 - f + 1.5), fill=BLDG_LINE, outline="")
        n = max(2, round((b["x1"] - b["x0"]) / 18))
        for i in range(n + 1):
            x = b["x0"] + i * (b["x1"] - b["x0"] - 1.5) / n
            c.create_rectangle(X(x), Y(top), X(x + 1.5), Y(215), fill=BLDG_LINE, outline="")
        c.create_text(X((b["x0"] + b["x1"]) / 2), Y(top - 6), text="Building", fill=TEXT, font=("Helvetica", max(8, int(3.4 * s))))

        # targets
        for l in g.loads:
            ty = 215 - l.th - l.ht
            c.create_rectangle(X(l.tr - l.wd / 2), Y(ty), X(l.tr + l.wd / 2), Y(ty + l.ht), outline=ACCENT, width=2, dash=(4, 3))
            self.badge(X(l.tr), Y(ty - 4), l.id, s)

        # loads not on the hook (placed loads sit on targets)
        for l in g.loads:
            if l.state != "hooked":
                self.draw_load(l.cx, l.bottom, l, X, Y, s)

        # crane (rotates about the base while tipping)
        ang = 0.0
        if g.mode == "tipping":
            p = min(1.0, g.tip_t / (TIP_SECONDS * 0.85))
            ang = math.radians(80 * p * p)
        ca, sa = math.cos(ang), math.sin(ang)

        def rot(x, y):
            dx, dy = x - 8, y - 215
            return 8 + dx * ca - dy * sa, 215 + dx * sa + dy * ca

        def poly(pts, fill, outline=CRANE_DARK, width=1):
            flat = []
            for x, y in pts:
                rx, ry = rot(x, y)
                flat += [X(rx), Y(ry)]
            c.create_polygon(flat, fill=fill, outline=outline, width=width)

        def rect(x0, y0, x1, y1, fill, outline=CRANE_DARK):
            poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, outline)

        def line(x0, y0, x1, y1, fill=CRANE_DARK, width=1):
            a, bb = rot(x0, y0), rot(x1, y1)
            c.create_line(X(a[0]), Y(a[1]), X(bb[0]), Y(bb[1]), fill=fill, width=width)

        rect(-8, 209, 8, 215, CRANE)
        rect(-3, 15, 3, 209, "#f7d56a")
        for yy in range(15, 209, 6):                       # lattice
            line(-3, yy, 3, yy + 6)
            line(3, yy, -3, yy + 6)
        rect(-35, 12, 155, 17, CRANE)
        rect(-35, 17, -25, 25, CRANE)
        rect(4, 17, 12, 25, CRANE)
        poly([(-3, 12), (0, 3), (3, 12)], CRANE)
        line(0, 3, 150, 12)
        line(0, 3, -30, 12)

        # safe-reach strip above the jib, only while a load is on the hook
        if st["hk"]:
            green, safe = reach_of(st["W"])
            gE, sE = min(R_MAX, max(R_MIN, green)), min(R_MAX, max(R_MIN, safe))
            for a, b, col in ((R_MIN, gE, OK), (gE, sE, WARN), (sE, R_MAX, BAD)):
                if b > a:
                    poly([(a, 7.5), (b, 7.5), (b, 11.5), (a, 11.5)], col, "")

        r, h = g.r, g.h
        line(r, 21, r, 215 - h - 5)                        # cable
        rect(r - 4, 17, r + 4, 21, CRANE)                  # trolley
        hk = st["hk"]
        if hk:
            rect(r - hk.wd / 2, 215 - h, r + hk.wd / 2, 215 - h + hk.ht, hk.color, "#3b2a1a")
        rect(r - 1, 215 - h - 5, r + 1, 215 - h - 2, TEXT, TEXT)
        hx, hy = rot(r, 215 - h - 1.3)
        c.create_oval(X(hx - 2), Y(hy - 2), X(hx + 2), Y(hy + 2), fill=TEXT, outline=TEXT)
        if hk:
            self.badge(X(rot(r, 215 - h - 4)[0]), Y(rot(r, 215 - h - 4)[1]), hk.id, s)

        if st["hk"]:
            lx, ly = rot(min(140, max(38, sE)), 3.0)
            lab = "Safe reach: %d ft" % safe
            fs = max(9, int(4.4 * s))
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):          # light outline so it reads on the sky
                c.create_text(X(lx) + dx, Y(ly) + dy, text=lab, fill=SKY, font=("Helvetica", fs, "bold"))
            c.create_text(X(lx), Y(ly), text=lab, fill=TEXT, font=("Helvetica", fs, "bold"))

        # radius scale along the ground
        for v in range(0, 151, 25):
            c.create_line(X(v), Y(215), X(v), Y(218), fill=TEXT)
            c.create_text(X(v), Y(225), text="%d ft" % v, fill=TEXT, font=("Helvetica", max(8, int(3.4 * s))))

        # warning banner and score messages
        if g.mode in ("running", "paused") and st["warn"]:
            c.create_rectangle(W / 2 - 150, H * 0.22, W / 2 + 150, H * 0.22 + 38, fill=WARN_BG, outline=WARN, width=2)
            c.create_text(W / 2, H * 0.22 + 19, text="Warning: 90% of capacity", fill=WARN, font=FONT_B)
        y = 12
        for text, kind, _ in self.toasts:
            col = OK if kind == "pos" else BAD
            c.create_rectangle(10, y, 10 + 8.2 * len(text) + 16, y + 28, fill="#ffffff", outline=col, width=2)
            c.create_text(18, y + 14, text=text, anchor="w", fill=col, font=("Helvetica", 11, "bold"))
            y += 34
        if g.mode == "tipping":
            c.create_text(W / 2, H * 0.12, text="Crane tipped over", fill=BAD, font=FONT_BIG)

        self.update_panels(st)

    def badge(self, x, y, n, s):
        rr = 2.2 * s
        self.scene.create_oval(x - rr, y - rr, x + rr, y + rr, fill=ACCENT, outline="")
        self.scene.create_text(x, y, text=str(n), fill="#ffffff", font=("Helvetica", max(7, int(2.8 * s)), "bold"))

    def draw_load(self, cx, bottom, l, X, Y, s):
        self.scene.create_rectangle(X(cx - l.wd / 2), Y(215 - bottom - l.ht), X(cx + l.wd / 2), Y(215 - bottom),
                                    fill=l.color, outline="#3b2a1a")
        self.badge(X(cx), Y(215 - bottom - l.ht - 4), l.id, s)

    # ----- drawing: load chart (viewBox 360 x 215; radius 20..150 ft maps to x 50..340)
    @staticmethod
    def cx(r): return 50 + (r - 20) * (290 / 140.0)

    @staticmethod
    def cy(w): return 170 - w * 0.0068182

    def draw_chart_static(self):
        c = self.chart
        for w in (5000, 10000, 15000, 20000):
            c.create_line(50, self.cy(w), 340, self.cy(w), fill="#cfd8e1")
        for w in (0, 5000, 10000, 15000, 20000):
            c.create_text(46, self.cy(w) + 3, text=num(w), anchor="e", fill=MUTED, font=("Helvetica", 9))
        # over capacity shading, 90% line and capacity steps
        pts = [(20, 20000), (50, 20000), (50, 13000), (75, 13000), (75, 9000), (100, 9000), (100, 7000),
               (125, 7000), (125, 5500), (150, 5500)]
        shade = [(self.cx(20), 20), (self.cx(150), 20)] + [(self.cx(r), self.cy(w)) for r, w in reversed(pts)]
        c.create_polygon([v for p in shade for v in p], fill="#f3c3c3", outline="")
        c.create_line([v for r, w in pts for v in (self.cx(r), self.cy(w * 0.9))], fill=WARN, dash=(5, 4), width=2)
        c.create_line([v for r, w in pts for v in (self.cx(r), self.cy(w))], fill=TEXT, width=2)
        for r, w in TABLE:
            x, y = self.cx(r), self.cy(w)
            c.create_oval(x - 3.5, y - 3.5, x + 3.5, y + 3.5, fill="#ffffff", outline=TEXT, width=2)
        c.create_line(50, 170, 340, 170, fill=MUTED)
        c.create_line(50, 20, 50, 170, fill=MUTED)
        for r in (20, 50, 75, 100, 125, 150):
            c.create_text(self.cx(r), 184, text=str(r), fill=MUTED, font=("Helvetica", 9))
        c.create_text(195, 203, text="Radius (ft)", fill=TEXT, font=("Helvetica", 10))
        c.create_text(4, 8, text="Allowed load (lb)", anchor="w", fill=TEXT, font=("Helvetica", 10))

    # ----- readouts, job list, details
    def update_panels(self, st):
        g = self.game
        cls = st["cls"]
        self.v_level.set(str(g.level + 1))
        self.v_time.set(clock(g.time_left))
        self.v_score.set(num(g.score()))
        self.rv["radius"].config(text="%s ft" % num(g.r, 1))
        self.rv["hook"].config(text="%s ft" % num(g.h, 1))
        self.rv["load"].config(text="%s, %s lb" % (st["hk"].name, num(st["W"])) if st["hk"] else "none")
        self.rv["cap"].config(text="%s lb" % num(st["cap"]))
        self.rv["util"].config(text=" %s %% " % num(st["u"] * 100, 1), fg=CLS_FG[cls], bg=CLS_BG[cls])
        texts = {"ok": "Safe (under 90% of capacity)", "warn": "Warning: 90% of capacity", "bad": "Over capacity: crane tips"}
        self.rv_status.config(text=texts[cls] if st["hk"] else "No load on hook")
        # chart marker
        self.chart.delete("marker", "reach")
        if st["hk"]:
            green, safe = reach_of(st["W"])
            xr = self.cx(min(R_MAX, max(R_MIN, safe)))
            self.chart.create_line(xr, 20, xr, 170, fill=TEXT, dash=(2, 3), width=2, tags="reach")
            self.chart.create_text(min(300, max(90, xr)), 12, text="Safe reach %d ft" % safe, fill=TEXT,
                                   font=("Helvetica", 10, "bold"), tags="reach")
        x, y = self.cx(g.r), self.cy(st["W"])
        self.chart.create_oval(x - 6, y - 6, x + 6, y + 6, fill=CLS_FG[cls], outline="#ffffff", width=2, tags="marker")
        # job list (rebuilt only when it changes)
        rows = tuple((l.id, l.name, num(l.w), "%d, %d" % (l.tr, l.th), LOAD_STATUS[l.state]) for l in g.loads)
        if rows != self.jobs_cache:
            self.tree.delete(*self.tree.get_children())
            for row in rows:
                self.tree.insert("", "end", values=row)
            self.jobs_cache = rows
        # details
        if self.show_details.get():
            self.dv["r"].config(text=num(g.r, 2))
            self.dv["tab"].config(text=str(st["table_r"]))
            self.dv["cap"].config(text=num(st["cap"]))
            self.dv["load"].config(text=num(st["W"]))
            self.dv["util"].config(text=num(st["u"] * 100, 2))
            green, safe = reach_of(st["W"]) if st["hk"] else (None, None)
            self.dv["green"].config(text=str(green) if st["hk"] else "-")
            self.dv["safe"].config(text=str(safe) if st["hk"] else "-")
            self.dv["fh"].config(text=num(g.last_fall[0], 1) if g.last_fall else "-")
            self.dv["ft"].config(text=num(g.last_fall[1], 2) if g.last_fall else "-")
            if self.root.focus_get() is not self.set_entry:
                self.set_r.set("%.1f" % g.r)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
