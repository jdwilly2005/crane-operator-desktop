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

# ---- results
print("| Test | Expected (source) | Actual | Pass? |")
print("|---|---|---|---|")
for test, exp, act, ok in rows:
    print("| %s | %s | %s | %s |" % (test, exp, act, "Pass" if ok else "FAIL"))
failed = [r[0] for r in rows if not r[3]]
print()
print("%d of %d cases pass." % (len(rows) - len(failed), len(rows)))
sys.exit(1 if failed else 0)
