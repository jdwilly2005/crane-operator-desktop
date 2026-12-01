# Crane Operator (Desktop): Spec

Draft 1. Option A: a port of the Crane Operator web app to a Tkinter desktop app, plus two new features (save / open game files, export results to CSV). The rules, equations and load chart are carried over unchanged from the web spec.

## Overview
Crane Operator is a Python desktop app (`python app.py`). A Tkinter canvas shows a side view of a tower crane, a building under construction and a staging area. The player moves the trolley and hook with the keyboard, picks up loads and sets each on its target before time runs out. Every frame the app compares the load to the load chart at the current radius, using the next larger radius rule: it warns at 90% and tips the crane above 100%. A step-line plot of the load chart, live readouts and a job list sit beside the scene. The game is scored with a time bonus and penalties and ends with a score breakdown. The port includes the web app's Levels and safe-reach overlay. New in the desktop version: saving and opening a game as a file, and exporting results to a CSV file.

## 1. Purpose
A side-view tower crane game. The player runs the crane with the keyboard, picks up loads from a staging area, and sets them on target spots on a building under construction before time runs out, without overloading and tipping the crane. For construction students learning how a load chart limits what a crane can lift at a given radius.

## 2. Inputs
Decisions: the trolley moves in and out along a fixed jib (no jib swing), so radius is the horizontal distance from the mast. Motion is constant speed: it moves while a key is held and stops when released.

| Input | Units | Range | Default | Control |
|---|---|---|---|---|
| Trolley position (radius) | ft | 20 to 150 | 50 | Left / Right arrow keys or A / D (hold to move); Shift = fine control (25% speed) |
| Hook height above ground | ft | 0 to 190 (the jib is 200 ft; the hook stops 10 ft below it) | 190 | Up / Down arrow keys or W / S (hold to move); Shift = fine control |
| Pick up / release load | none | n/a | n/a | Space bar, or the Grab / Release button |
| Pause / resume | none | n/a | running | P key or Pause button |
| Start / restart | none | n/a | n/a | Start button (title card), Restart button (any time) |
| Time limit | s | 60 to 600 | 180 | Drop-down on the title card (choosing a level sets that level's time) |
| Level | none | 1 to 3 | 1 | Drop-down on the title card |
| Save game / Open game | none | n/a | n/a | File menu (Save game..., Open game...), Ctrl+S / Ctrl+O |
| Export results | none | n/a | n/a | File menu (Export results to CSV...), also a button on the end screen |
| Set trolley radius (testing aid) | ft | 20 to 150 | 50 | Entry box in the details panel |

Speeds: trolley 10 ft/s, hook 15 ft/s. A full trolley sweep from 20 to 150 ft takes 13 s.

Hook limits: the hook cannot go below 0 ft, or below the top of whatever it is resting on, and cannot go above 190 ft.

### Loads and targets (Level 1)
Hook and rigging weight is included in the load weight `W` shown to the player (no separate hook weight).

| Load | Weight (lb) | Size (ft, w x h) | Start radius (ft) | Target radius (ft) | Target height (ft) |
|---|---|---|---|---|---|
| Rebar bundle | 3,000 | 8 x 2 | 22 | 80 | 40 |
| Concrete bucket | 8,000 | 5 x 5 | 31 | 100 | 60 |
| Steel beam | 12,000 | 20 x 2 | 58 | 75 | 80 |
| Precast panel | 6,000 | 10 x 8 | 41 | 125 | 40 |

Levels 2 and 3 are listed under Features.

### Pick-up and release rules
- Pick up: Space attaches the nearest load whose attachment point is within 3 ft (horizontal) and 3 ft (vertical) of the hook. Space with nothing in range does nothing.
- If a load is picked up where its weight already exceeds capacity at the current radius (`u > 1.00`), the crane tips immediately.
- Release: Space lets go. If the load lands within 3 ft (horizontal) of its target and is set down from no more than 3 ft above it, it counts as placed. Otherwise it falls and lies where it lands, with a 50 point score penalty. A load that falls can be picked up again.

### Input safety rules
- Left and Right (or Up and Down) held together cancel and give no motion.
- The trolley stops at 20 ft and 150 ft. The hook stops at its limits (0 and 190 ft).
- After a tip-over or when time runs out, all motion keys are disabled until Restart.
- If the app window loses focus the game pauses, so the timer and loads do not jump on return.
- Motion uses elapsed time, not frames, so it moves at the same speed on any computer.
- Typing in a text box (the set-radius entry) does not move the crane.
- Opening a file that is not a valid game file shows an error message and leaves the current game unchanged.

## 3. Calculations
Variables: `r` = radius (ft), `W` = load weight (lb, including hook), `C(r)` = capacity (lb), `u = W / C(r)` = utilization.

Load chart (example, not from a real crane):

| Radius (ft) | Capacity (lb) |
|---|---|
| 50 | 20,000 |
| 75 | 13,000 |
| 100 | 9,000 |
| 125 | 7,000 |
| 150 | 5,500 |

**Reading the chart (conservative).** `C(r)` is the capacity of the smallest table radius that is at least `r`:
- `r <= 50`: `C = 20,000 lb`
- `50 < r <= 75`: `C = 13,000 lb`
- `75 < r <= 100`: `C = 9,000 lb`
- `100 < r <= 125`: `C = 7,000 lb`
- `125 < r <= 150`: `C = 5,500 lb`

The trolley can travel from 20 to 150 ft, so `r` is never above 150 ft or below 20 ft. The comparison uses the exact `r`, not the rounded number shown on screen.

**Radius.** The load hangs straight below the trolley (no swing), so the load radius equals the trolley radius, measured horizontally from the mast centerline. The load's width does not matter.

**Rules:**
- `u = W / C(r)` is computed every frame while a load is on the hook. With nothing on the hook, `u = 0`.
- `u >= 0.90` and `u <= 1.00`: warning banner ("90% of capacity"). Exactly 100% warns but does not tip.
- `u > 1.00`: tip-over (animation, game over), including at the moment of pick-up.
- Because `C(r)` drops in steps, moving outward past 75, 100, 125 or 150 ft with a load can jump `u` from below 90% to over 100% in one frame.
- A load's weight `W` never changes while it is on the hook.

**Game flow:**
- Win: all loads in the level are placed on their targets. The game stops and the time bonus is added.
- Lose: the crane tips, or the timer reaches 0 s. The game stops with the points earned so far and no time bonus.
- Each target holds one load. Releasing a load on an occupied target counts as off-target.

**Falling loads.** The hook and loads pass in front of the building with no collisions. A load released off target falls with `g = 32.2 ft/s^2` (`h = 0.5 g t^2`) until it reaches the ground or the highest floor surface below it, then stays there until picked up again.

**Score:**
- +100 points for each load placed on its target.
- +1 point for each second of time left when the last load is placed (win only).
- -25 points the first time the 90% warning starts for a given load (at most once per load).
- -50 points each time a load is released off target.
- The score is never below 0.

## 4. Outputs
**Side view.** A Tkinter canvas showing the crane (mast, jib, trolley, cable, hook), the building with a target marker for each load, the staging area with the loads, and the ground. Placed loads sit on their targets. A load on the hook hangs below it. The canvas scales with the window and keeps the same scale in both directions.

**Live readouts** (every number has its units):

| Readout | Format | When no load is on the hook |
|---|---|---|
| Radius | 0.1 ft | still shown |
| Hook height | 0.1 ft | still shown |
| Load on hook | name and weight in lb with thousands separator | "none" |
| Capacity at this radius | lb with thousands separator | still shown |
| Utilization | 0.1 %, colored green below 90%, amber from 90 to 100%, red above 100% | 0.0 % |
| Time left | m:ss | still shown |
| Score | whole points | still shown |

**Load chart plot.** Capacity (lb) against radius (ft), drawn as the step line the app uses, with the five table points marked, a dashed 90% line, the area above the capacity line shaded as over capacity, and a marker at the current radius and load weight (green, amber or red like the utilization). Drawn on a Tkinter canvas.

**Warnings.** At 90% to 100% a banner says "Warning: 90% of capacity" in text (not just color). Above 100% the crane tips: the mast and jib rotate over and a "Crane tipped over" message appears. The animation lasts about 3 seconds.

**Job list.** A table listing each load with weight (lb), target radius and height (ft), and a status: waiting, on hook, placed, or dropped.

**Score feedback.** Each score change flashes on screen when it happens (+100, -25, -50) with the reason.

**Pause.** A "Paused" message covers the side view.

**End screen.** A win, tip-over or time-up message, then a score breakdown: loads placed (x 100), time bonus, warning penalties, off-target penalties, final score, the total across levels won, and buttons for Restart, Next level (after a win) and Export results.

**Details panel (closed by default).** A "Show details" toggle opens a table with the exact radius (ft), the table radius used (ft), capacity (lb), load (lb) and utilization (%) to 2 decimals, the green and safe reach (ft), the last fall height (ft) and fall time (s), and the "Set trolley radius (ft)" box (a testing aid).

## 5. Look and feel
**Platform widgets.** Standard Tkinter (`tkinter` and `ttk`). A menu bar with File (Save game, Open game, Export results to CSV, Quit). Window opens at about 1200 x 760 px and can be resized; minimum size about 900 x 600 px.

**Layout.** A top bar with level, time left, score, and the Pause and Restart buttons. The side view fills the left two thirds. The right column stacks, from top: live readouts, the load chart plot, the job list, and the details panel.

**Style.** Flat construction look: light sky background, yellow crane, gray building, orange safety accents. Text is at least 11 pt. Colors never carry meaning alone: the utilization states also have text. Every number shows its units.

**When the app first opens.** The idle scene is visible (trolley at 50 ft, hook at the top, loads in the staging area) with a title card over it showing the goal, the controls, the level and time-limit drop-downs and a Start button. The timer starts when Start is pressed.

**Feel.** Motion is smooth and uses elapsed time. Buttons use plain labels such as "Grab / Release". Dialogs for saving, opening and exporting use the system file dialogs and show a message when they succeed or fail. No sign-in.

## 6. Validation
Rule used: next larger radius (conservative). The tests use the 12,000 lb steel beam and the 8,000 lb concrete bucket. To reach an exact radius, the details panel has the "Set trolley radius (ft)" box. Hand values were worked by hand in the web app homework (source: the web app spec, Section 6); they are repeated here. Each test is run by a script (`validate.py`) against the same functions the app uses, and at least one is confirmed by the user in the running app.

### A. Allowed load by hand (hand calculation from the load chart)
| Case | Radius | Conservative `C(r)` |
|---|---|---|
| Just inside a table radius | 74 ft | 13,000 lb |
| Just outside a table radius | 76 ft | 9,000 lb |
| On a table radius | 100 ft | 9,000 lb |
| Step edge, on the radius | 75.0 ft | 13,000 lb |
| Step edge, just past | 75.1 ft | 9,000 lb |

### B. Warning and tip points (hand calculation)
Warning when `u >= 0.90`, tip when `u > 1.00`.

| Test | Load | Radius | `u` by hand | Expected |
|---|---|---|---|---|
| B1 | Steel beam, 12,000 lb | 74 ft | 12,000 / 13,000 = 92.3% | Warning, no tip |
| B2 | Steel beam, 12,000 lb | 76 ft | 12,000 / 9,000 = 133.3% | Tip |
| B3 | Concrete bucket, 8,000 lb | 100 ft | 8,000 / 9,000 = 88.9% | No warning, no tip |
| B4 | Concrete bucket, 8,000 lb | 101 ft | 8,000 / 7,000 = 114.3% | Tip |
| B5 | Steel beam, 12,000 lb | 75.0 ft | 12,000 / 13,000 = 92.3% | Warning, no tip |
| B6 | Steel beam, 12,000 lb | 75.1 ft | 12,000 / 9,000 = 133.3% | Tip |

### C. Pick-up check (hand calculation)
A beam resting at 74.5 ft, hooked with the trolley at 75.4 ft: `C = 9,000 lb`, `u = 133.3%`, so the crane tips at pick-up. Hooked from 74.0 ft: `u = 92.3%`, warning, no tip.

### D. Fall time (hand calculation)
A load released off target with its bottom 40 ft above the ground: `t = sqrt(2 x 40 / 32.2) = 1.576 s`. Pass if the app shows 1.58 s within 0.02 s.

### E. Property checks (no hand value needed)
- E1, capacity never increases with radius: for every radius `r1 < r2` from 20 to 150 ft in 0.1 ft steps, `C(r2) <= C(r1)`.
- E2, proportionality: at a fixed radius, doubling the load weight doubles `u` (checked at 60, 90 and 120 ft with the bucket weight and twice it).

### F. New feature checks
- F1, save / open: save a game partway through (Level 2, one load placed, one dropped, one on the hook with a warning, 123.4 s left, a score already saved for Level 1), open it, and every saved value (level, time left, radius, hook height, load states, scores) is the same as before saving; opening resumes paused; and ten kinds of bad file (not a game file, wrong version, level 9, radius 999 ft, time left above the limit, a missing load, an unknown load state, two loads on the hook, text where a number goes, not JSON at all) are each rejected with a message.
- F2, export matches the game: export a finished game (Level 3 won with 52 s left: hand 500 + 52 - 3 x 25 = 477 points, 5 loads placed, 3 warnings, 0 off-target) and a time-up game (Level 1: rebar bundle placed, bucket dropped off target: hand 100 - 50 = 50 points, 1 warning-free placement, 1 off-target), read each `.csv` back with the `csv` module, and the outcome, final score, loads placed, warnings and off-target counts equal the hand values and the end screen's numbers. Also checked: one row per load with the right name, weight and status, the same totals on every row, and units in the column headings.

## 7. Out of scope
- Real crane engineering: wind, ground bearing, counterweights, structural checks. The load chart is an example, not from a real crane.
- A swinging load: the load hangs straight below the trolley.
- Jib rotation and any 3D view.
- Collisions between the hook or loads and the building, and stacking loads on each other.
- Multiple cranes and multiplayer.
- Sound.
- Remapping keys.
- Touch controls (the web app's phone buttons are not ported).

## Platform
- Python 3.9 or newer, run with `python app.py`.
- Interface: `tkinter` and `tkinter.ttk` (standard library). Drawing on `tkinter.Canvas`.
- Saving and opening: `json` (standard library).
- CSV export: `csv` (standard library). No extra packages are needed, so there is nothing to install.
- Tested on macOS. Needs a Python build with a working Tk (python.org installers include one; the macOS system Python ships an old Tk 8.5).
- No network access and no sign-in.

## Features
### Ported from the web app
- **Levels.** Three levels, each with its own loads, targets, building shape and time limit (data below). The title card has a level drop-down and the end screen offers "Next level" after a win. Each level keeps its own score and the end screen shows the total across levels won.
- **Safe-reach overlay.** While a load is on the hook, the jib is shaded green up to the green reach, amber to the safe reach and red beyond, with a "Safe reach: N ft" label and a vertical marker on the load chart. Green reach is the largest table radius with capacity at least `W / 0.90`; safe reach is the largest with capacity at least `W`; 0 ft if none. Hand check (steel beam): green 50 ft, safe 75 ft.

**Built (stage 4).** The strip sits above the jib and tips over with the crane, the label "Safe reach: N ft" sits above it, the load chart gets a dotted vertical line labeled with the safe reach, and the details panel lists the green and safe reach (a dash when nothing is on the hook). Validation test H checks the reach of six loads against the hand values (steel beam 50 / 75 ft, concrete bucket 100 / 100 ft, precast panel 125 / 125 ft, rebar bundle 150 / 150 ft, HVAC unit 50 / 75 ft, generator 75 / 100 ft), that green reach is never beyond safe reach, and that a load too heavy for every radius gives 0 ft.

| Level | Building (radius, height) | Time limit | Loads (weight lb, start radius ft, target radius ft, target height ft) |
|---|---|---|---|
| 1 | 70 to 135 ft, 80 ft tall | 180 s | Rebar bundle 3,000 (22, 80, 40); Concrete bucket 8,000 (31, 100, 60); Steel beam 12,000 (58, 75, 80); Precast panel 6,000 (41, 125, 40) |
| 2 | 70 to 150 ft, 110 ft tall | 150 s | Pipe bundle 4,500, 12 x 2 ft (24, 110, 50); Generator 9,000, 6 x 5 ft (36, 90, 60); Window pallet 2,500, 8 x 6 ft (46, 140, 90); Steel column 11,000, 14 x 2 ft (61, 70, 100) |
| 3 | 72 to 150 ft, 120 ft tall | 120 s | HVAC unit 13,000, 6 x 6 ft (21, 75, 120); Concrete bucket 8,000, 5 x 5 ft (28, 100, 40); Precast panel 6,000, 10 x 8 ft (37, 125, 80); Curtain wall 5,000, 5 x 8 ft (46, 150, 100); Steel beam 12,000, 20 x 2 ft (60, 75, 100) |

Floors are every 20 ft (Levels 1 and 3) or every 10 ft (Level 2).

**Built (stage 3).** The title card has a Level drop-down that also sets that level's time limit, the top bar shows the level, the end screen has a "Next level" button after a win (not after Level 3), and the end screen lists the total across levels won. Restarting keeps the scores of levels already won. Validation test G checks that every target is reachable and on a floor, and that scripted full runs of Levels 2 and 3 score 476 and 477 points as worked by hand.

### New in the desktop version (the two added features)
- **Feature A: Save and open game files.** File > Save game writes the current game to a `.json` file: level, time limit and time left, trolley radius, hook height, which load is on the hook, each load's position, state, warning flag and drop count, and the scores of levels already won. File > Open game reads it back and resumes paused. A file that is not a valid game file is rejected with a message and the current game is kept.

**Built (stage 5).** File > Save game (Ctrl+S, Cmd+S on a Mac) and File > Open game (Ctrl+O, Cmd+O) use the system file dialogs. The file is plain JSON, so it can be read in any text editor. Saving pauses a running game first. A finished game (end screen or tip-over) cannot be saved. Opening checks every value (ranges, load list, states, at most one load on the hook) before replacing the current game.
- **Feature B: Export results to CSV.** File > Export results to CSV (or the end-screen button) writes a `.csv` file with one row per load and a header row. Columns: level, outcome (win, tipped or time up), time limit (s), time left (s), load name, weight (lb), target radius (ft), target height (ft), status, warned (yes/no), off-target releases, and the game-level totals repeated on each row (loads placed, warnings, off-target releases, final score in points). The file opens directly in Excel, Numbers or pandas. Column headings carry units.

**Built (stage 6).** File > Export results to CSV and an "Export results" button on the end screen use the system file dialog. A game in progress can also be exported (the outcome column says "in progress", and a running game is paused first). The columns are: Level, Outcome, Time limit (s), Time left (s), Load, Weight (lb), Target radius (ft), Target height (ft), Status, Warned (yes/no), Off-target releases (this load), Loads placed (total), Warnings (total), Off-target releases (total), Final score (points).

## Build stages
Build one stage at a time, run the validation cases, and commit before the next. Build only the stage asked for.

| # | Stage | What gets built | What to check when it's done |
|---|---|---|---|
| 1 | First working version | `app.py` with the window, canvas scene, trolley and hook motion, loads, load chart rules, utilization, warning, tip-over, timer, falling loads, score, end screen, restart, job list, readouts, load chart plot and details panel (Level 1 only). `README.md` (no `requirements.txt`: only the standard library is used). | App opens and plays a full Level 1 game. Trolley goes 20 to 150 ft in 13 s. |
| 2 | Validation | `validate.py` runs Sections 6 A to E, fills in the Validation results table, user confirms one case in the app. | All rows pass. Commit as the validated version. |
| 3 | Levels | Level data, level drop-down, Next level, total across levels. | Level 2 and 3 targets reachable; scores match the formula. |
| 4 | Safe-reach overlay | Jib shading, label, chart marker, details rows. | Reach values match the hand check. |
| 5 | Feature A | Save and open game files. | Test F1 passes. |
| 6 | Feature B | Export results to CSV. | Test F2 passes. |

After every stage, rerun `validate.py` and report any change.

## Validation results
Latest run: after the CSV export (2026-11-30), with `python validate.py`, which tests the same `Game` class the app uses. Expected values are hand calculations from the load chart in Section 3 (tests A to D, hand values carried over from the web app spec; the Level 2 and 3 scores in G, the reaches in H, and the scores in F2 are hand values worked from the score formula) or properties that need no hand value (E1, E2, the green-never-beyond-safe check in H, the save / open round trip in F1, and the CSV matching the game in F2).

| Test | Expected (source) | Actual | Pass? |
|---|---|---|---|
| A: 74 ft | 13,000 lb (hand, load chart) | 13,000 lb | Pass |
| A: 76 ft | 9,000 lb (hand, load chart) | 9,000 lb | Pass |
| A: 100 ft | 9,000 lb (hand, load chart) | 9,000 lb | Pass |
| A: 75.0 ft | 13,000 lb (hand, load chart) | 13,000 lb | Pass |
| A: 75.1 ft | 9,000 lb (hand, load chart) | 9,000 lb | Pass |
| B1: beam at 74 ft | 92.3% (hand), warning | 92.31%, warning | Pass |
| B2: beam at 76 ft | 133.3% (hand), tip | 133.33%, tip | Pass |
| B3: bucket at 100 ft | 88.9% (hand), none | 88.89%, none | Pass |
| B4: bucket at 101 ft | 114.3% (hand), tip | 114.29%, tip | Pass |
| B5: beam at 75.0 ft | 92.3% (hand), warning | 92.31%, warning | Pass |
| B6: beam at 75.1 ft | 133.3% (hand), tip | 133.33%, tip | Pass |
| C: pick up from 75.4 ft | 133.3% (hand), tip at pick-up | 133.33%, tip | Pass |
| C: pick up from 74.0 ft | 92.3% (hand), warning at pick-up | 92.31%, warning | Pass |
| D: fall time, 40 ft | 1.58 s (hand: sqrt(2x40/32.2) = 1.576 s) | 40.0 ft, 1.58 s | Pass |
| E1: capacity never increases with radius | C(r2) <= C(r1) for every r1 < r2 (1,301 radii) | 0 violations | Pass |
| E2: doubling the load doubles utilization | u(2W) = 2 x u(W) at 60, 90, 120 ft | 60 ft: 61.54% -> 123.08%; 90 ft: 88.89% -> 177.78%; 120 ft: 114.29% -> 228.57% | Pass |
| G: Level 1 targets reachable | u <= 100% at every target, every target on a floor | highest u = 92.3% (Steel beam), on floors: yes | Pass |
| G: Level 2 targets reachable | u <= 100% at every target, every target on a floor | highest u = 100.0% (Generator), on floors: yes | Pass |
| G: Level 3 targets reachable | u <= 100% at every target, every target on a floor | highest u = 100.0% (HVAC unit), on floors: yes | Pass |
| G: Level 2 full run, 101 s left | 4 x 100 + 101 - 1 x 25 = 476 points (hand) | 476 points, 1 warnings, mode end | Pass |
| G: Level 3 full run, 52 s left | 5 x 100 + 52 - 3 x 25 = 477 points (hand) | 477 points, 3 warnings, mode end | Pass |
| G: total across levels won | Level 3 only: 477 points | 477 points (levels [3]) | Pass |
| H: reach, Steel beam 12,000 lb | green 50 ft, safe 75 ft (hand) | green 50 ft, safe 75 ft | Pass |
| H: reach, Concrete bucket 8,000 lb | green 100 ft, safe 100 ft (hand) | green 100 ft, safe 100 ft | Pass |
| H: reach, Precast panel 6,000 lb | green 125 ft, safe 125 ft (hand) | green 125 ft, safe 125 ft | Pass |
| H: reach, Rebar bundle 3,000 lb | green 150 ft, safe 150 ft (hand) | green 150 ft, safe 150 ft | Pass |
| H: reach, HVAC unit (Level 3) 13,000 lb | green 50 ft, safe 75 ft (hand) | green 50 ft, safe 75 ft | Pass |
| H: reach, Generator (Level 2) 9,000 lb | green 75 ft, safe 100 ft (hand) | green 75 ft, safe 100 ft | Pass |
| H: green reach never beyond safe reach | green <= safe for every load from 500 to 20,000 lb | holds | Pass |
| H: load too heavy for every radius | 0 ft, 0 ft (spec: 0 if none qualifies) | 0 ft, 0 ft | Pass |
| F1: save, then open | every saved value comes back the same (level, time, position, loads, score) | identical | Pass |
| F1: the saved game is a real mid-game state | 1 placed, 1 dropped, 1 on hook, 1 warning; score 100 - 25 - 50 = 25 (hand) | 1 placed, 1 drops, Generator on hook, 1 warnings; score 25 | Pass |
| F1: opening resumes paused | mode paused | mode paused | Pass |
| F1: bad files are rejected | all 11 bad files raise a message | 11 of 11 rejected | Pass |
| F2: export of a won game | 5 rows; win; score 477; 5 placed; 3 warnings; 0 off-target (hand) | 5 rows; win; score 477; 5 placed; 3 warnings; 0 off-target | Pass |
| F2: one row per load, totals repeated | load names, weights and status match; 3 loads warned; same totals on every row | match | Pass |
| F2: export of a time-up game | time up; score 50; 1 placed; 0 warnings; 1 off-target; dropped bucket (hand) | time up; score 50; 1 placed; 0 warnings; 1 off-target (rows add to 1); bucket Dropped | Pass |
| F2: units in the column headings | (lb), (ft), (s) and (points) in the headings | found | Pass |

38 of 38 cases pass. The 16 cases in A to E also passed on the stage 2 build, the 22 cases through G after Levels, the 30 cases through H after the overlay, and the 34 cases through F1 after Save / Open.

**Confirmed by the user in the app (2026-11-30):** test B1. With the steel beam on the hook and the trolley set to 74 ft, the user checked the details panel and the warning banner, and the result matched the hand value (92.3%, warning, no tip). The user ran this themselves; the agent did not.

The user also reported (2026-11-30) playing Levels 2 and 3 all the way through, trying File > Save game and File > Open game and File > Export results to CSV with the real file dialogs, and following the README steps on their own machine, all without any issue. These are the user's own reports; the numbers for F1 and F2 above come from the script.

