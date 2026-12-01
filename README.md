# Crane Operator (desktop)

A Tkinter game that teaches how a crane load chart limits what can be lifted at a given radius. Move the trolley and hook, pick up the numbered loads, and set each on its target before time runs out. Go over the load chart and the crane tips over.

This is a desktop port of the Crane Operator web app, with three levels, a safe-reach overlay, saving and opening games, and exporting results to CSV.

## Install
You need Python 3.9 or newer with Tkinter. **No other packages are needed**, so there is nothing to `pip install`.

- **Windows and macOS:** install Python from https://www.python.org/downloads/ (the installer includes Tkinter).
- **Linux:** `sudo apt install python3-tk`
- **macOS warning:** the Python that comes with macOS (3.9, Tk 8.5) can freeze or draw badly. Use Python from python.org instead. To check which Tk you have, run `python3 -c "import tkinter; print(tkinter.TkVersion)"`. It should print 8.6 or higher.

Built and tested with Python 3.15 and Tk 9.0 on macOS.

## Run
```
python app.py
```
Use `python3 app.py` if `python` is not found. Press Start on the title card. Pick a level and a time limit first if you like.

## Controls
| Key | Action |
|---|---|
| Left / Right, or A / D | Trolley in / out |
| Up / Down, or W / S | Hook up / down |
| Shift | Fine control (25% speed) |
| Space | Grab / release the load |
| P | Pause / resume |
| Ctrl+S (Cmd+S on a Mac) | Save game |
| Ctrl+O (Cmd+O on a Mac) | Open game |

The game pauses if the window loses focus.

## How to play
1. Fly the hook down to a numbered load and press Space to grab it. It must be within 3 ft of the hook.
2. Carry it to its dashed target on the building (the Job list shows each target as ft out, ft high) and press Space to set it down within 3 ft of the target and no more than 3 ft above it.
3. Watch the readouts and the load chart. At 90% of capacity a warning shows (-25 points once per load). Over 100% the crane tips over and the game ends.
4. A load released off target falls and costs 50 points. You can pick it up again.
5. Place every load to win. You score 100 points per load, plus 1 point per second left.

While a load is on the hook, the strip above the jib shows the **safe reach**: green where the load is under 90% of capacity, amber from there to 100%, and red beyond. The load chart shows the same safe reach as a dotted line.

## Levels
Pick Level 1, 2 or 3 on the title card (each has its own loads, building and time limit). After a win, "Next level" appears. The end screen shows the total across the levels you have won.

## Saving and opening a game
- **File > Save game** (Ctrl+S) writes the current game to a `.json` file. You can save while playing or paused, not after the game is over.
- **File > Open game** (Ctrl+O) reads a saved file and resumes it paused. If the file is not a valid game file, a message appears and your current game stays as it was.

## Exporting results
**File > Export results to CSV** (or the "Export results" button on the end screen) writes a `.csv` file with one row per load: outcome, time, load name, weight (lb), target (ft), status, warnings, off-target releases and the final score (points). It opens in Excel, Numbers or any text editor. You can export a game that is still in progress.

## Details panel
"Show details" (under the Job list) opens a table of exact numbers (radius, table radius used, capacity, load, utilization, safe reach, last fall) and a "Set trolley radius (ft)" box for checking values by hand. The right-hand column scrolls if the window is short.

## Validation
```
python validate.py
```
runs the validation cases from `spec.md` (Section 6) on the same game rules the app uses and prints a table of expected and actual values. It exits with an error if any case fails. The results are in the "Validation results" section of `spec.md`.

## Files
- `app.py`: the app (game rules in the `Game` class, interface in `App`)
- `validate.py`: the validation cases
- `spec.md`: the spec, validation cases and results
- `prompts.md`: the log of requests to the coding agent
- `AGENTS.md`: instructions for the coding agent
