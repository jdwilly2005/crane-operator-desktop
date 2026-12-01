# Prompt log

## 1. 2026-11-30
**Prompt:** "I need some help with this assignment for my coding class. I've included the instructions as a PDF, as well as the crane operator assignment from the web app assignment that we can potentially port as a desktop app." (with the desktop app homework PDF, and the web app's AGENTS.md, index.html, prompts.md and spec.md attached)

**Agent did:** Read the PDF and the web app files, checked the Python setup (Python 3.9, Tkinter, matplotlib present; pandas and openpyxl missing), and recommended Option A (port Crane Operator). Asked three questions: which option, which new features, and where the project should live.

**Worked / user changed:** Chose Option A, the new features "Save / open game files" and "Export game results to Excel", and a new `crane-operator-desktop` folder.

## 2. 2026-11-30
**Prompt:** (answers to the three questions: Option A; save / open game files and export game results to an Excel file; new `crane-operator-desktop` folder)

**Agent did:** Created the folder and git repo, wrote `AGENTS.md`, this log, and a first-draft `spec.md` ported from the web spec (seven sections plus Platform, the two ported web features, and the two new features, with a validation table still to fill in).

**Worked / user changed:** The user read the draft and changed one thing: they asked for a CSV export instead of an Excel export (entry 3). Everything else in the draft was kept.

## 3. 2026-11-30
**Prompt:** "actually, let's just do csv instead of excel if thats ok"

**Agent did:** Changed Feature B from an Excel export to a CSV export in `spec.md` (overview, inputs, outputs, menu, test F2, platform, features, build stages). CSV uses the standard library, so `openpyxl` and `requirements.txt` are no longer needed.

**Worked / user changed:** The user accepted the revised spec as written and went on to ask for stage 1 (entry 4).

## 4. 2026-11-30
**Prompt:** "Yes, build stage 1"

**Agent did:** Built stage 1 (first working version) from the Build stages section of `spec.md`: `app.py` with a Tkinter window, canvas side view, trolley and hook motion, Level 1 loads, load chart rules, warning banner, tip-over animation, timer, falling loads, score, end screen, job list, readouts, load chart plot and details panel. The game rules live in a `Game` class with no Tkinter code in it, so `validate.py` can test them in stage 2. Wrote `README.md`.

**Worked / user changed:** The game rules passed a scripted check without a window (trolley sweep 13.0 s, a full Level 1 game scoring 555, fall time 1.58 s). The agent could not open the window itself because the system Python's Tk 8.5 hangs on this Mac, and it replaced a rotated chart label that Tk 8.5 does not support. After the user installed a newer Python (entry 5), the user ran the app and said it looks good and is running (entry 6). The user later played far enough to pick up the steel beam in the app (entry 13).

## 5. 2026-11-30
**Prompt:** "wait for my test, can you walk me through what i need to install?"

**Agent did:** Held off on stage 2 and explained how to install Python from python.org (which includes Tk 8.6), check the Tk version, and run `app.py`.

**Worked / user changed:** The user installed Python from python.org and checked it in the Terminal: Python 3.15.2 with Tk 9.0. The agent then ran the app on that Python and it started without errors, and the user ran it from the project folder.

## 6. 2026-11-30
**Prompt:** "looks good, it's running" (with a screenshot of the app, paused, at 2:57)

**Agent did:** Looked at the screenshot and found two cut-off texts in the job list ("Concrete bucke" and the "Target (ft out, ft high)" heading). Widened the job list columns and shortened the "Dropped (pick up again)" status to "Dropped".

**Worked / user changed:** The user said the app looks good and is running and sent a screenshot. The screenshot showed two cut-off texts in the job list, which the agent fixed in this entry. The user did not ask for any other change.

## 7. 2026-11-30
**Prompt:** "Yes, build stage 2"

**Agent did:** Built stage 2 (validation) from the Build stages section of `spec.md`: `validate.py` runs Section 6 tests A, B1 to B6, C, D and the two property checks E1 and E2 against the same `Game` class the app uses, prints a results table, and exits with an error if any test fails. Pasted the results into the Validation results section of `spec.md`.

**Worked / user changed:** All 16 cases passed on the first run. To check the script can fail, the agent changed the 75 ft capacity in a scratch copy and 5 cases failed as expected. The user then confirmed case B1 in the app themselves (entry 13).

## 8. 2026-11-30
**Prompt:** "Yes, build Levels"

**Agent did:** Built the Levels feature (stage 3) from the Features section of `spec.md`: level data for three levels, a level drop-down on the title card that also sets that level's time limit, a "Next level" button after a win, and a total score across the levels won. Added validation test G (every target is reachable, and scripted full runs of Levels 2 and 3 match the score formula) and reran all cases.

**Worked / user changed:** The 22 validation cases passed (16 earlier cases plus the new Level checks). A scripted run through all three levels in the window found a real bug from stage 1: winning by pressing Space never showed the end screen, because the window only noticed a mode change inside its timer. The agent fixed it so the timer checks the mode every tick. The user restarted the app and confirmed the level drop-down works on the title card (entries 9 and 10). The agent checked the Level 2 and 3 scores with scripted full runs that matched the hand values (476 and 477 points), and the user later reported playing Levels 2 and 3 all the way through without any issue (entry 22).

## 9. 2026-11-30
**Prompt:** "I'm not seeing the levels selection from a title card, do i need to restart the app?"

**Agent did:** Explained that a running Python app does not pick up code changes, so the window has to be closed and `python3 app.py` run again.

**Worked / user changed:** The user restarted the app, as explained, and the Level drop-down then appeared (entry 10).

## 10. 2026-11-30
**Prompt:** "ok, level selection is working from the title card"

**Agent did:** Recorded that the Level drop-down works after a restart.

**Worked / user changed:** The user confirmed in the app that level selection works from the title card. The old window had only been running the earlier code.

## 11. 2026-11-30
**Prompt:** "Test first"

**Agent did:** Waited and did not build the safe-reach overlay. Gave the user the steps for the in-app checks.

**Worked / user changed:** The agent waited and built nothing. The user ran the app to test, and could not find the "Set trolley radius" box (entry 12), which led to a layout fix.

## 12. 2026-11-30
**Prompt:** "Type 74 in "Set trolley radius (ft)" and press Return. I'm not seeing this, is there somewhere i should be looking?"

**Agent did:** Found a layout problem: the "Show details" box is at the bottom of the right column, and when opened it grows below the bottom edge of the window, so the "Set trolley radius" box is off screen. Made the right column scrollable (scroll bar and mouse wheel) and scroll down automatically when "Show details" is opened.

**Worked / user changed:** The agent made the right column scrollable and the user ran the app again. The set-radius box was reachable and the user's test passed (entry 13).

## 13. 2026-11-30
**Prompt:** "test was successful"

**Agent did:** Recorded the user's in-app confirmation of test B1 in the Validation results section of `spec.md`.

**Worked / user changed:** The user ran test B1 in the app themselves (steel beam on the hook, trolley set to 74 ft) and it passed.

## 14. 2026-11-30
**Prompt:** "Yes, build overlay"

**Agent did:** Built the safe-reach overlay (stage 4) from the Features section of `spec.md`: while a load is on the hook, a strip above the jib is green up to the green reach, amber to the safe reach and red beyond, with a "Safe reach: N ft" label; the load chart gets a dotted vertical line at the safe reach; and the details panel lists the green and safe reach. Added validation test H (reach values worked by hand for six loads, plus a green-never-above-safe check) and reran all cases.

**Worked / user changed:** All 30 validation cases pass (the six reaches match the hand values). The agent checked in a window that the details panel shows 50 and 75 ft for the steel beam but could not take a screenshot, so the look of the strip is not yet seen. The user then tried it in the app and said it looks good.

## 15. 2026-11-30
**Prompt:** "Looks good" (after trying the safe-reach overlay in the app)

**Agent did:** Recorded the user's check of the overlay in entry 14.

**Worked / user changed:** The user checked the overlay in the app and was happy with it. No changes.

## 16. 2026-11-30
**Prompt:** "Yes, build Save/Open"

**Agent did:** Built Feature A (save and open game files, stage 5) from the Features section of `spec.md`: a File menu with Save game and Open game (Ctrl+S, Ctrl+O), a JSON file holding the whole game, strict checks when opening so a bad file is rejected with a message and the current game is kept, and opening resumes paused. Added validation tests F1 (round trip, and files that must be rejected) and reran all cases.

**Worked / user changed:** All 34 validation cases pass (4 new F1 cases). A window check with stubbed file dialogs saved a Level 2 game, opened it from Level 1 with the load still on the hook and the game paused, and a junk file was rejected with the game unchanged. The agent also tightened one of its own sloppy new checks. The user later tried File > Save game and File > Open game with the real dialogs and reported no issue (entry 22).

## 17. 2026-11-30
**Prompt:** "Yes, build CSV export"

**Agent did:** Built Feature B (export results to CSV, stage 6) from the Features section of `spec.md`: File > Export results to CSV and an Export results button on the end screen, writing one row per load with the game totals repeated on each row, using only Python's `csv` module. Added validation test F2 (a finished game and a time-up game are exported, read back, and compared with the score and counts) and reran all cases.

**Worked / user changed:** All 38 validation cases pass (4 new F2 cases). The first run of the new test crashed because it reused a variable name from the script's own results list; the agent renamed it. A window check finished Level 3, pressed the Export results button with a stubbed file dialog, and read the file: 545 points (500 + 120 - 75) on every row with three warnings flagged. The user later tried Export results with the real dialog and reported no issue (entry 22).

## 18. 2026-11-30
**Prompt:** "Yes, finish the README"

**Agent did:** Rewrote `README.md` so it covers install, run, controls, the safe-reach overlay, levels, saving and opening games, exporting results to CSV, and how to run the validation script. Then zipped the project, unzipped the copy into a new empty folder, and ran the validation script and the app from there, as the TA will.

**Worked / user changed:** The agent zipped the project without the git folder, unzipped it into a new empty folder, and ran `python validate.py` (38 of 38 pass) and the app (it opens and starts a game) from there. It also found that a compiled `__pycache__` file had been committed by accident and removed it from git. The user later followed the README on their own machine and reported no issue (entry 22).

## 19. 2026-11-30
**Prompt:** "Yes, push to GitHub"

**Agent did:** Checked whether the GitHub CLI is signed in and whether the repository already has a remote, then asked the user how to name and share the new repository before publishing anything.

**Worked / user changed:** The user chose a public repository named `crane-operator-desktop`. When asked, the user also chose to rewrite the 19 local commits to their GitHub no-reply address before publishing, because the commits carried a real name and personal email. The agent made the rewrite (same files, new hashes), then created the repository and pushed. The repository address is in the Learning Suite submission comments.

## 20. 2026-11-30
**Prompt:** "what is still missing from prompts.md"

**Agent did:** Searched `prompts.md` for entries that still have placeholder text or say the user has yet to test something, and listed them for the user.

**Worked / user changed:** The agent found 5 entries with placeholder text (2, 3, 5, 9, 11) and 6 more that said the user still had to test something (4, 6, 7, 8, 16, 17, 18, counting entry 4). The user then asked the agent to fill them in (entry 21).

## 21. 2026-11-30
**Prompt:** "just fill in the prompts.md for me with what was done"

**Agent did:** Filled in the "Worked / user changed" line of every entry that was still a placeholder or said the user had yet to test something. Each line says only what actually happened in this session (what the user answered, ran, confirmed or asked to change next). Where the user has not reported trying something, the line says so instead of claiming it worked.

**Worked / user changed:** The agent filled in the lines using only what happened in the session. Three items were still open because the user had not reported them (playing Levels 2 and 3, the real Save / Open and Export dialogs, and the README steps); the user then reported all three done without issue (entry 22).

## 22. 2026-11-30
**Prompt:** "I completed all of this without issue." (about playing Levels 2 and 3 through, trying Save / Open and Export results with the real file dialogs, and following the README on their own machine)

**Agent did:** Updated entries 8, 16, 17, 18 and 21 to record the user's report, and added a line to the Validation results section of `spec.md` saying the user also tried Save / Open and the CSV export in the app.

**Worked / user changed:** The user reported that all three checks worked without any issue. No changes were asked for.

## 23. 2026-11-30
**Prompt:** "Yes, push"

**Agent did:** Pushed the latest commits (the filled-in prompt log and the spec update) to the GitHub repository.

**Worked / user changed:** The push succeeded and GitHub shows the same commits as the local repository.

## 24. 2026-11-30
**Prompt:** "zip the project folder for me"

**Agent did:** Zipped the project folder into `crane-operator-desktop.zip` (next to the folder, not inside it), leaving out `__pycache__`, `.DS_Store` and the `.git` folder (the git folder stores the GitHub username in its settings, and the grader sees the history on GitHub), then unzipped a copy into a new empty folder and ran `python validate.py` from it. Also removed the GitHub address from entry 19, since the assignment says to keep names out of the files.

**Worked / user changed:** The zip unzips cleanly and the validation script passes from the unzipped copy. Nothing was changed by the user.

## 25. 2026-11-30
**Prompt:** "Yes, push"

**Agent did:** Pushed the last prompt-log commits to GitHub so the repository matches the zip.

**Worked / user changed:** The push succeeded. Nothing was changed by the user.
