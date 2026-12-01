"""Validation cases from Section 6 of spec.md, run against the same Game class the app uses.

Run with:  python validate.py
Prints a results table (expected versus actual) and exits with an error if any case fails.
Hand values come from the load chart in spec.md (Section 3) and hand calculations in Section 6.
"""
import math
import sys

import app

rows = []   # (test, expected, actual, passed)


def record(test, expected, actual, passed):
    rows.append((test, expected, actual, bool(passed)))


def beam_or_bucket_on_hook(name):
    """New running game with the named load picked up at its start radius."""
    g = app.Game(0)
    g.start()
    l = next(x for x in g.loads if x.name == name)
    g.r, g.h = float(l.sr), float(l.ht)
    l.bottom = 0.0
    g.after_move()
    g.pick_up()
    assert g.hooked() is l, "could not pick up " + name
    return g, l


# ---- A. Allowed load by hand (conservative rule)
for label, r, hand in (("A: 74 ft", 74, 13000), ("A: 76 ft", 76, 9000), ("A: 100 ft", 100, 9000),
                       ("A: 75.0 ft", 75.0, 13000), ("A: 75.1 ft", 75.1, 9000)):
    c = app.capacity(r)
    record(label, "%s lb (hand, load chart)" % format(hand, ","), "%s lb" % format(c, ","), c == hand)

# ---- B. Warning and tip points by hand
B = (("B1: beam at 74 ft", "Steel beam", 74.0, 12000 / 13000, "warning"),
     ("B2: beam at 76 ft", "Steel beam", 76.0, 12000 / 9000, "tip"),
     ("B3: bucket at 100 ft", "Concrete bucket", 100.0, 8000 / 9000, "none"),
     ("B4: bucket at 101 ft", "Concrete bucket", 101.0, 8000 / 7000, "tip"),
     ("B5: beam at 75.0 ft", "Steel beam", 75.0, 12000 / 13000, "warning"),
     ("B6: beam at 75.1 ft", "Steel beam", 75.1, 12000 / 9000, "tip"))
for label, name, r, u_hand, want in B:
    g, l = beam_or_bucket_on_hook(name)
    g.set_radius(r)
    st = g.status()
    if g.mode == "tipping":
        got = "tip"
    elif st["warn"]:
        got = "warning"
    else:
        got = "none"
    u = st["u"] * 100
    record(label, "%.1f%% (hand), %s" % (u_hand * 100, want), "%.2f%%, %s" % (u, got),
           got == want and abs(u - u_hand * 100) < 0.05)

# ---- C. Pick-up check: beam lying at 74.5 ft, hooked from 75.4 ft and from 74.0 ft
for label, r_pick, want, u_hand in (("C: pick up from 75.4 ft", 75.4, "tip", 12000 / 9000),
                                    ("C: pick up from 74.0 ft", 74.0, "warning", 12000 / 13000)):
    g, l = beam_or_bucket_on_hook("Steel beam")
    g.set_radius(74.5)
    g.release()                                   # off target: -50 points, falls to the ground
    while l.state == "falling":
        g.update(0.01, set(), False)
    l.warned = False                              # a fresh pick-up warning, as in the hand check
    g.set_radius(r_pick)
    g.h = l.bottom + l.ht                         # hook on the beam
    g.after_move()
    g.pick_up()
    st = g.status()
    got = "tip" if g.mode == "tipping" else ("warning" if st["warn"] else "none")
    record(label, "%.1f%% (hand), %s at pick-up" % (u_hand * 100, want), "%.2f%%, %s" % (st["u"] * 100, got),
           got == want and abs(st["u"] * 100 - u_hand * 100) < 0.05)

# ---- D. Fall time from 40 ft
g, l = beam_or_bucket_on_hook("Steel beam")
g.set_radius(50.0)
g.h = 42.0                                        # beam bottom 40 ft above the ground
g.after_move()
g.release()
while l.state == "falling":
    g.update(0.001, set(), False)
H, t = g.last_fall
t_hand = math.sqrt(2 * 40 / 32.2)
record("D: fall time, 40 ft", "%.2f s (hand: sqrt(2x40/32.2) = %.3f s)" % (t_hand, t_hand),
       "%.1f ft, %.2f s" % (H, t), abs(t - 1.58) <= 0.02 and abs(H - 40.0) < 1e-6)

# ---- E1. Property: capacity never increases with radius (20 to 150 ft in 0.1 ft steps)
radii = [i / 10.0 for i in range(200, 1501)]
bad = [(a, b) for a, b in zip(radii, radii[1:]) if app.capacity(b) > app.capacity(a)]
record("E1: capacity never increases with radius", "C(r2) <= C(r1) for every r1 < r2 (1,301 radii)",
       "%d violations" % len(bad), not bad)

# ---- E2. Property: doubling the load doubles utilization at a fixed radius
ok, parts = True, []
for r in (60.0, 90.0, 120.0):
    g = app.Game(0)
    l = g.loads[1]
    l.state = "hooked"
    g.r = r
    u1 = g.status()["u"]
    l.w *= 2
    u2 = g.status()["u"]
    ok = ok and abs(u2 - 2 * u1) < 1e-12
    parts.append("%.0f ft: %.2f%% -> %.2f%%" % (r, u1 * 100, u2 * 100))
record("E2: doubling the load doubles utilization", "u(2W) = 2 x u(W) at 60, 90, 120 ft",
       "; ".join(parts), ok)

# ---- G. Levels: every target is reachable, and a scripted full run matches the score formula
for li in range(len(app.LEVELS)):
    g = app.Game(li)
    worst = max((l.w / app.capacity(l.tr), l.name) for l in g.loads)
    on_floor = all(l.th in g.bld["floors"] for l in g.loads)
    record("G: Level %d targets reachable" % (li + 1), "u <= 100% at every target, every target on a floor",
           "highest u = %.1f%% (%s), on floors: %s" % (worst[0] * 100, worst[1], "yes" if on_floor else "no"),
           worst[0] <= 1.0 and on_floor)

# Hand: warnings = loads whose u is 90% to 100% at the start or target radius (levels 2 and 3 from spec.md)
for li, left, warns_hand in ((1, 101, 1), (2, 52, 3)):
    g = app.Game(li)
    g.start()
    g.time_left = float(left)
    for l in g.loads:
        g.r, g.h = float(l.sr), float(l.ht)
        l.bottom = 0.0
        g.after_move()
        g.pick_up()
        g.set_radius(l.tr)
        g.h = l.th + l.ht
        g.after_move()
        g.release()
    placed, warns, drops = g.counts()
    hand = len(g.loads) * 100 + left - 25 * warns_hand
    record("G: Level %d full run, %d s left" % (li + 1, left),
           "%d x 100 + %d - %d x 25 = %d points (hand)" % (len(g.loads), left, warns_hand, hand),
           "%d points, %d warnings, mode %s" % (g.score(), warns, g.mode),
           g.score() == hand and warns == warns_hand and g.mode == "end" and g.outcome == "win")
    if li == 2:
        won, total = g.won_total()
        record("G: total across levels won", "Level 3 only: 477 points", "%d points (levels %s)" % (total, won),
               total == hand)

# ---- H. Safe-reach overlay: green and safe reach worked by hand (spec.md, Feature 2)
# Hand: safe reach = farthest table radius with capacity >= W; green reach = farthest with capacity >= W / 0.90.
H = (("Steel beam", 12000, 50, 75), ("Concrete bucket", 8000, 100, 100), ("Precast panel", 6000, 125, 125),
     ("Rebar bundle", 3000, 150, 150), ("HVAC unit (Level 3)", 13000, 50, 75), ("Generator (Level 2)", 9000, 75, 100))
for name, w, g_hand, s_hand in H:
    green, safe = app.reach_of(w)
    record("H: reach, %s %s lb" % (name, format(w, ",")), "green %d ft, safe %d ft (hand)" % (g_hand, s_hand),
           "green %d ft, safe %d ft" % (green, safe), (green, safe) == (g_hand, s_hand))
ok = all(app.reach_of(w)[0] <= app.reach_of(w)[1] for w in range(500, 20001, 500))
record("H: green reach never beyond safe reach", "green <= safe for every load from 500 to 20,000 lb",
       "holds" if ok else "violated", ok)
none = app.reach_of(25000)
record("H: load too heavy for every radius", "0 ft, 0 ft (spec: 0 if none qualifies)", "%d ft, %d ft" % none, none == (0, 0))

# ---- F1. Save and open: round trip, and bad files are rejected
import copy
import json
import os
import tempfile


def snapshot(g):
    """Every value a saved game must bring back."""
    return {"level": g.level, "mode": g.mode, "time_limit": g.time_limit, "time_left": g.time_left,
            "r": g.r, "h": g.h, "score": g.score(), "counts": g.counts(), "level_scores": list(g.level_scores),
            "last_fall": g.last_fall,
            "loads": [(l.id, l.state, l.cx, l.bottom, l.warned, l.drops) for l in g.loads]}


g = app.Game(1)                                    # Level 2, partway through
g.level_scores = [555, None, None]
g.start()
g.time_left = 123.4
pipe, gen, pallet = g.loads[0], g.loads[1], g.loads[2]
g.r, g.h = float(pipe.sr), float(pipe.ht); pipe.bottom = 0.0; g.after_move(); g.pick_up()      # place the pipe bundle
g.set_radius(pipe.tr); g.h = pipe.th + pipe.ht; g.after_move(); g.release()
g.r, g.h = float(pallet.sr), float(pallet.ht); pallet.bottom = 0.0; g.after_move(); g.pick_up()  # drop the pallet
g.set_radius(60.0); g.h = 30.0; g.after_move(); g.release()
while pallet.state == "falling":
    g.update(0.01, set(), False)
g.r, g.h = float(gen.sr), float(gen.ht); gen.bottom = 0.0; g.after_move(); g.pick_up()           # generator on the hook
g.set_radius(90.0); g.h = 77.5; g.after_move()                                                  # at 100%: warned
g.mode = "paused"
before = snapshot(g)
path = os.path.join(tempfile.mkdtemp(), "save.json")
app.save_game(g, path)
after = snapshot(app.load_game(path))
record("F1: save, then open", "every saved value comes back the same (level, time, position, loads, score)",
       "identical" if before == after else "differs: %s" % {k: (before[k], after[k]) for k in before if before[k] != after[k]},
       before == after)
record("F1: the saved game is a real mid-game state", "1 placed, 1 dropped, 1 on hook, 1 warning; score 100 - 25 - 50 = 25 (hand)",
       "%d placed, %d drops, %s on hook, %d warnings; score %d" % (g.counts()[0], g.counts()[2], g.hooked().name, g.counts()[1], g.score()),
       g.counts() == (1, 1, 1) and g.hooked() is gen and pallet.state == "ground" and g.score() == 25)
resumed = app.load_game(path)
record("F1: opening resumes paused", "mode paused", "mode " + resumed.mode, resumed.mode == "paused")

good = json.load(open(path))
def broken(change):
    d = copy.deepcopy(good)
    change(d)
    return d
bad_files = [
    ("not a game file", {"hello": 1}),
    ("not an object", [1, 2, 3]),
    ("wrong version", broken(lambda d: d.update(version=99))),
    ("level 9", broken(lambda d: d.update(level=9))),
    ("radius 999 ft", broken(lambda d: d.update(r=999))),
    ("time left above the limit", broken(lambda d: d.update(time_left=d["time_limit"] + 1))),
    ("missing load", broken(lambda d: d["loads"].pop())),
    ("unknown load state", broken(lambda d: d["loads"][0].update(state="flying"))),
    ("two loads on the hook", broken(lambda d: [d["loads"][0].update(state="hooked"), d["loads"][1].update(state="hooked")])),
    ("text where a number goes", broken(lambda d: d.update(h="high"))),
]
rejected = []
for label, d in bad_files:
    try:
        app.Game.from_dict(d)
    except ValueError:
        rejected.append(label)
notjson = os.path.join(os.path.dirname(path), "notjson.json")
open(notjson, "w").write("this is not json {")
try:
    app.load_game(notjson)
except ValueError:
    rejected.append("not JSON at all")
record("F1: bad files are rejected", "all %d bad files raise a message" % (len(bad_files) + 1),
       "%d of %d rejected" % (len(rejected), len(bad_files) + 1), len(rejected) == len(bad_files) + 1)

# ---- F2. CSV export matches the screen
import csv


def read_csv(game):
    out = os.path.join(tempfile.mkdtemp(), "results.csv")
    app.export_results(game, out)
    with open(out, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def place_all(g, left):
    g.start()
    g.time_left = float(left)
    for l in g.loads:
        g.r, g.h = float(l.sr), float(l.ht)
        l.bottom = 0.0
        g.after_move()
        g.pick_up()
        g.set_radius(l.tr)
        g.h = l.th + l.ht
        g.after_move()
        g.release()


# A finished win: Level 3 with 52 s left (hand: 500 + 52 - 75 = 477, three warnings)
g = app.Game(2)
place_all(g, 52)
crows = read_csv(g)
got = (len(crows), crows[0]["Outcome"], crows[0]["Final score (points)"], crows[0]["Loads placed (total)"],
       crows[0]["Warnings (total)"], crows[0]["Off-target releases (total)"])
want = (5, "win", "477", "5", "3", "0")
record("F2: export of a won game", "5 rows; win; score 477; 5 placed; 3 warnings; 0 off-target (hand)",
       "%d rows; %s; score %s; %s placed; %s warnings; %s off-target" % got, got == want)
same_totals = all(r["Final score (points)"] == crows[0]["Final score (points)"] for r in crows)
loads_ok = [r["Load"] for r in crows] == [l.name for l in g.loads] and \
           [int(r["Weight (lb)"]) for r in crows] == [l.w for l in g.loads] and all(r["Status"] == "Placed" for r in crows)
warned_ok = sum(r["Warned (yes/no)"] == "yes" for r in crows) == 3
record("F2: one row per load, totals repeated", "load names, weights and status match; 3 loads warned; same totals on every row",
       "match" if (same_totals and loads_ok and warned_ok) else "differs", same_totals and loads_ok and warned_ok)

# A time-up game: place the rebar bundle, drop the bucket off target (hand: 100 - 50 = 50 points)
g = app.Game(0)
g.start()
l1, l2 = g.loads[0], g.loads[1]
g.r, g.h = float(l1.sr), float(l1.ht); l1.bottom = 0.0; g.after_move(); g.pick_up()
g.set_radius(l1.tr); g.h = l1.th + l1.ht; g.after_move(); g.release()
g.r, g.h = float(l2.sr), float(l2.ht); l2.bottom = 0.0; g.after_move(); g.pick_up()
g.set_radius(60.0); g.h = 30.0; g.after_move(); g.release()
while l2.state == "falling":
    g.update(0.01, set(), False)
g.time_left = 0.0
g.end_game("time")
crows = read_csv(g)
got = (crows[0]["Outcome"], crows[0]["Final score (points)"], crows[0]["Loads placed (total)"],
       crows[0]["Warnings (total)"], crows[0]["Off-target releases (total)"],
       sum(int(r["Off-target releases (this load)"]) for r in crows), crows[1]["Status"])
want = ("time up", "50", "1", "0", "1", 1, "Dropped")
record("F2: export of a time-up game", "time up; score 50; 1 placed; 0 warnings; 1 off-target; dropped bucket (hand)",
       "%s; score %s; %s placed; %s warnings; %s off-target (rows add to %d); bucket %s" % got, got == want)
record("F2: units in the column headings", "(lb), (ft), (s) and (points) in the headings",
       "found" if all(u in " ".join(crows[0].keys()) for u in ("(lb)", "(ft)", "(s)", "(points)")) else "missing",
       all(u in " ".join(crows[0].keys()) for u in ("(lb)", "(ft)", "(s)", "(points)")))

# ---- results
print("| Test | Expected (source) | Actual | Pass? |")
print("|---|---|---|---|")
for test, exp, act, ok in rows:
    print("| %s | %s | %s | %s |" % (test, exp, act, "Pass" if ok else "FAIL"))
failed = [r[0] for r in rows if not r[3]]
print()
print("%d of %d cases pass." % (len(rows) - len(failed), len(rows)))
sys.exit(1 if failed else 0)
