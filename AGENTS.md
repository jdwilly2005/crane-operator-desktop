# Agent instructions

Project: Crane Operator (desktop), a Python Tkinter port of the Crane Operator web app, for CCE 270.

## Rules
- Read `spec.md` before every build request. It is the source of truth.
- Build only the stage or feature the user asks for. Do not build ahead.
- Run the app with `python app.py`. Use Tkinter for the interface. Keep extra packages to the ones listed in the Platform section of `spec.md`.
- Do not change equations or the load chart in `spec.md` without asking the user.
- After every change, rerun the validation cases in `spec.md` (Section 6) and report expected versus actual values.
- Commit after each step (spec draft, spec revision, first working version, validated version, each feature). Use short messages that name the step.
- Do not put a name or NetID in any file.

## Prompt log
Before doing anything else on each request, append the user's request to `prompts.md`:
- Number it, add the date, and quote the user's prompt as written.
- Add one line on what the agent did or suggested.
- Add one line on whether it worked, and what the user changed or rejected, if anything.
Never skip an entry. The user will read and correct the log before turning it in.
