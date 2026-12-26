# Plan: the training viewer in Dear PyGui

Status: **outline, waits for the trial**, 2026-12-26. It covers "Voice specialists". Classes and methods of each step are planned in detail, and approved, when that step begins. Research: `docs/gui_research/dear_pygui.md`. Trial: `docs/plans/dpg_trial_app_plan.md`.

## 1. Where we stand

| Part | Packages | Lines | What happens |
|---|---|---|---|
| Draws the window (customtkinter, tkinter) | 29 | 7,606 | Written anew |
| Everything else: programs, trainings, ratings, settings | 123 | 23,466 | Stays as it is |

The window is already separate from the trainings: they are processes of their own and go on when it closes. So both windows can exist side by side and use the same files. The old one is removed only when the new one can do everything.

The older training window (evolution monitor) is not part of this plan. It has its own pages, and is worth translating only if you still use it.

## 2. What becomes what

| Today | New | Remark |
|---|---|---|
| `QuietWindow` | `QuietStart` | From the trial |
| `MonitorTheme` | `DesktopTheme` | The colours move to a class without tkinter, because `ModelHistory` uses them too |
| `SpecialistStudio` | Application frame on `DesktopLoop` | Header, tabs, line for messages, Apply bar |
| `NetworkCanvas` | `NetworkDrawing` | New: zoom and moving |
| `PickList`, `GenerationTable`, `ProgramTable`, `ProgramCell` | `LineTable`, and a table of cells | |
| `ScoreChart`, `ProgressChart`, `PopulationChart`, `PopulationView` | Charts of Dear PyGui | New: zoom, values at the mouse |
| `CurveEditor`, `CurveTable` | `CurvePlot` | From the trial |
| `SplitSliders`, `ValueSlider`, `MixTable` | `SliderGroup`, one slider with a number | From the trial |
| `FieldSheet`, `StepEditor`, `SizePanel`, `RewardSheet` | One form class | Same rule: a value counts after Return or when the field is left |
| `RunLists`, `BatchView`, `ModelCard` | The same parts on the page Models | |
| `UndoBar` | The same, with key handlers | `ChangeHistory` and `SettingsState` stay; `SettingsState` gets an interface instead of the pages |
| `StagesPage`, `ModelsPage`, `GeneralPage`, `RatingPanel` | One class per page, without rules of their own | Rules that are still in the pages move to classes without a window first |

## 3. Order

Every step ends with a window you can use, and with the same tests passing for the old and the new one.

| Step | Contents | Why here |
|---|---|---|
| 0 | The trial, and your decision | Nothing below begins before that |
| 1 | Take the rules out of the pages: what `StagesPage`, `GeneralPage`, `RatingPanel` and `ModelsPage` decide goes to classes without a window. The old window uses them at once | The largest risk is losing behaviour. This step can be tested with the window we have |
| 2 | Frame: header, tabs, messages, Start, Stop, Start over, Pause, undo | Needed by all pages |
| 3 | Page Models, with cards, network, lists, batches, charts | Used most, and only reads |
| 4 | Page General and data, with all four tabs and the Apply bar | Most controls |
| 5 | Page Settings: programs, stages, goals | The last one that changes trainings |
| 6 | Both windows side by side for at least one complete program of yours | You compare them |
| 7 | The start file opens the new window. The old one stays for one more week, then it is removed together with customtkinter | Only after your word |

## 4. What must not get lost

A list is made in step 1 from the README and the tests, and every line is ticked in step 6. The most important ones:

- Training starts only by the button. "Start over" asks twice and starts nothing.
- "Stop training" ends everything at once.
- A change of the evaluation is a draft while a program trains, until "Apply".
- The window never takes the focus, the mouse or the front, and has low priority.
- Nothing scrolls except lists, also at 1240 x 760.
- Values that share a sum have sliders with locks. Drawn editors are large, and their values can be typed.
- Undo and redo of the last 5 changes, also for saved programs and drafts.
- Closing the window does not stop a training.

## 5. Risks

| Risk | What we do |
|---|---|
| Behaviour gets lost because it was only in a page | Step 1 before any new page; the list in section 4 |
| Two windows open at the same time overwrite each other's settings | A setting is read again before it is written (done for `studio.json` on 2026-12-26); the same is checked for the other files |
| The new window costs the training speed | Limit from the trial, measured again after step 3 |
| New features are wanted meanwhile | They are built in the old window until step 3, after that for a finished page only in the new one |
| Dear PyGui is no longer maintained | The rules do not know it. Only `tools/desktop_ui/` and the pages would be written again |

## 6. Afterwards: the main application

What this work leaves behind for it: a frame that does not disturb, the theme, form, sliders, tables, charts, and the way to test them. Its own hard part, the graph of the audio pipeline with live levels, needs a trial of its own with the node editor. It gets a separate plan.

Open: a new web interface ("Simply Voice") is being built at the same time in the branch `feature/IMPLEMENT-new_gui`. Whether the desktop application replaces it or stands beside it decides how much of that work is still worth doing.
