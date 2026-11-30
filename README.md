# Crane Operator (desktop)

A Tkinter game that teaches how a crane load chart limits what can be lifted at a given radius. Move the trolley and hook, pick up the numbered loads, and set each on its target before time runs out. Go over the load chart and the crane tips over.

## Install
Needs Python 3.9 or newer with Tkinter. No other packages are needed.

- Windows and macOS: install Python from python.org (it includes Tkinter).
- macOS note: the Python that comes with macOS uses an old Tk 8.5 and can look wrong or misbehave. If the window looks broken, use Python from python.org or Homebrew (`brew install python-tk`).
- Linux: `sudo apt install python3-tk`.

## Run
```
python app.py
```
(Use `python3 app.py` if `python` is not found.)

## Controls
| Key | Action |
|---|---|
| Left / Right, or A / D | Trolley in / out |
| Up / Down, or W / S | Hook up / down |
| Shift | Fine control (25% speed) |
| Space | Grab / release the load |
| P | Pause / resume |

"Show details" opens a table of exact numbers and a "Set trolley radius (ft)" box for checking values by hand.

## Files
- `app.py`: the app (game rules in the `Game` class, interface in `App`)
- `spec.md`: the spec, validation cases and results
- `prompts.md`: the log of requests to the coding agent
- `AGENTS.md`: instructions for the coding agent
