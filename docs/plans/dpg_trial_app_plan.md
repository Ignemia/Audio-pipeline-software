# Plan: a trial application with Dear PyGui

Status: **T1 to T3 are built, T4 is partly measured** (section 9), 2026-12-26. What is left needs the real screen and you. Start it with `tools/viewer_trial/viewer_trial.cmd`. Research: `docs/gui_research/dear_pygui.md`. The plan for the whole viewer, `docs/plans/dpg_viewer_translation_plan.md`, begins only if this trial passes.

## 1. Purpose

A small application that contains the hardest parts of our viewer and nothing else. It answers one question: is Dear PyGui good enough for our desktop applications? It is measured, and you use it yourself.

It runs beside today's window and does not replace it. It only reads the trainings. What you change in it goes to a copy of the settings, so no training is affected and it cannot start or stop one.

## 2. What it contains

| Page | Contents | What it tests |
|---|---|---|
| Models | Sounds, list of all trainings, progress bar, the network with zoom, weights after a click | Large drawings, long lists, data that changes while a training runs |
| Evaluation (practice) | Split of the points with locks, curve with points to drag, add and type, rewards, undo and redo | Our most demanding controls and forms |
| Line at the bottom | Graphics card, pictures a second, slowest picture, processor, memory | The measured limits below, visible all the time |

Not in it: starting and stopping, stages and goals, methods, card and runners, charts of the population.

## 3. When it has passed

All of these must hold:

| Question | Limit |
|---|---|
| Does it take the focus, the mouse or the front? | Never, in 20 starts on the real desktop while another program is used |
| Does the graphics card draw? | Always. The name of the card stands in the line at the bottom; the application refuses to start if only the processor could draw |
| Does it move smoothly? | At least 55 pictures a second while a network of 5,000 connections is zoomed, slowest picture under 50 ms |
| Does it rest? | Under 1 % of the processor and under 2 % of the graphics card when nothing happens |
| Does it slow a training down? | A NEAT generation takes at most 2 % longer than with today's window. Measured only during a training that you started |
| Is text sharp? | At 100, 125, 150 and 200 %, and after moving to another screen |
| Does everything fit? | No scrolling at 1240 x 760, except in lists |
| Do the controls do the same? | The same moves give the same values as today's controls |
| Is it stable? | 8 hours open beside a training: no crash, memory grows by less than 50 MB |
| Can it be tested by itself? | Every control is used by a script on an invisible desktop |
| Is it pleasant? | Your judgement after using it |

If one of the first five fails and cannot be repaired, the trial has failed, and I report what it was before anything else is built. The others can be repaired later, but are named.

## 4. Classes

As built; the signatures are taken from the code. `RewardSliders` and `CurveFields` were not in the first plan: they keep `EvaluationTrial` and `CurvePlot` small. `SegmentChoice`, `SlimSlider`, `NumberField`, `ProgressDrawing`, `SoundCard` and `SoundNews` came with the second version (section 9).

What later applications need too goes to `tools/desktop_ui/`, the trial itself to `tools/viewer_trial/`. Nothing goes to `src/` before the trial has passed. Every class has its own directory, as `AGENTS.md` asks.

### Shared: `tools/desktop_ui/`

**`GraphicsCard`** (`tools/desktop_ui/graphics_card/`): Never the card that Windows emulates with the processor: GpuAdapterProbe leaves it out.

```python
NONE: str = 'No graphics card can draw this window: only the processor is left.'
s_Cards() -> tuple[GpuAdapterInfo, ...]
s_Choose(wanted: str='') -> GpuAdapterInfo
```
- `s_Cards`: Return the cards; m_index is the number that Dear PyGui wants.
- `s_Choose`: Return the card with this in its name, else an NVIDIA card, else the first one.

**`QuietStart`** (`tools/desktop_ui/quiet_start/`): Dear PyGui activates its window when it shows it, and has no option against that.

```python
HOOK_CBT: int = 5
ACTIVATE: int = 5
REFUSED: int = 1
OUTSIDE: int = -32000
BOTTOM: int = 1
KEEP: int = 1 | 16 | 64
RESIZE: int = 4 | 16
LONGEST_NAME: int = 256
DARK: int = 20
ANSWERS: int = -4
PER_SCREEN: int = -4
POINTS: float = 96.0
s_User() -> Any
s_Find(title: str) -> int
s_Show(show: Callable[[], int], place: tuple[int, int]) -> int
s_SetAware() -> float
s_Scale(handle: int) -> float
s_Resize(handle: int, size: tuple[int, int]) -> bool
s_Dark(handle: int) -> bool
s_Close(handle: int) -> bool
```
- `s_User`: Return the Windows calls for windows, with the types that 64 bits need.
- `s_Find`: Return Dear PyGui's window in this thread, 0 without one; also one that is hidden.
- `s_Show`: Call show, which makes a window OUTSIDE and returns its handle, then put it in place.
- `s_SetAware`: Declare the program sharp on scaled screens; returns the scale of the main screen.
- `s_Scale`: Return the scale of the screen that a window is on.
- `s_Resize`: Give a window another size; Dear PyGui's own call for it would bring it to the front.
- `s_Dark`: Give a window a dark title bar, as today's window has.
- `s_Close`: Close a window whose Dear PyGui context is gone.

**`SegmentChoice`** (`tools/desktop_ui/segment_choice/`): Looks like the choices of today's window: one dark bar, the picked name on a light field.

```python
EDGE: int = 3
ROOM: int = 7
m_set(name: str) -> bool
m_pick(name: str) -> bool
```
- `m_set`: Show another name as picked; nobody is told.
- `m_pick`: A button was pressed; the picked one changes nothing.

**`SlimSlider`** (`tools/desktop_ui/slim_slider/`): Dear PyGui's own slider does the work and cannot be seen; the look is drawn over it.

```python
HIGH: int = 50
LINE_AT: int = 36
LINE_HIGH: int = 4
KNOB: int = 16
INSIDE: int = 2
GAP: int = 8
m_show(value: float, text: str='', held: bool=False) -> bool
```
- `m_show`: Show a value, and a text for it beside the free room; held: it cannot be moved.

**`NumberField`** (`tools/desktop_ui/number_field/`): A value counts after Return or when the field is left.

```python
LEAST: int = 4
m_set(text: str) -> bool
```
- `m_set`: Show a text in the middle.

**`ProgressDrawing`** (`tools/desktop_ui/progress_drawing/`): Takes the steps of ProgressChart and puts everything where that one does.

```python
HIGH: int = 170
LEVELS: tuple[float, ...] = (0.75, 1.0)
DASH: tuple[int, int] = (7, 4)
WORDS: int = 11
m_show(steps: list[dict[str, Any]]) -> bool
m_fit(wide: int) -> bool
```
- `m_show`: Draw steps with name, colour, minutes, used and values (0 to 1).
- `m_fit`: Take another width.

**`DesktopLoop`** (`tools/desktop_ui/desktop_loop/`): Draws up to MOST_PICTURES a second while somebody uses the window, a few pictures when there is news, and CALM_PICTURES otherwise: the card belongs to trainings and games.

```python
MOST_PICTURES: int = 60
CALM_PICTURES: int = 5
CALM_AFTER_SECONDS: float = 2.0
AFTER_NEWS: int = 3
INPUT: int = 1031
ANY: int = 1279
AVAILABLE: int = 4
PLACE: tuple[int, int] = (80, 60)
m_run(title: str, size: tuple[int, int], build: Callable[[], Any], card: str='', icon: str='') -> int
m_wake() -> bool
m_stop() -> bool
```
- `m_run`: Open the window quietly and draw until it is closed; returns the exit code.
- `m_wake`: Ask for a new picture, from any thread.
- `m_stop`: Close the window, from any thread.

**`BackgroundReader`** (`tools/desktop_ui/background_reader/`): Only the newest result is handed over: a slow window skips the ones before.

```python
EVERY_SECONDS: float = 1.5
END_SECONDS: float = 5.0
m_start(read: Callable[[], Any]) -> bool
m_newest() -> Any | None
m_hurry() -> bool
m_stop() -> bool
```
- `m_start`: Begin to read again and again; False when it already does.
- `m_newest`: Return a result that was not handed over yet, or None.
- `m_hurry`: Read now: something else was picked.
- `m_stop`: End the thread; False when it still reads.

**`DesktopTheme`** (`tools/desktop_ui/desktop_theme/`): The colours of today's windows. Sizes are for 100 % and grow with the screen's scale.

```python
LIBRARY: str = 'dearpygui.dearpygui'
PLAIN: str = 'C:/Windows/Fonts/segoeui.ttf'
BOLD: str = 'C:/Windows/Fonts/segoeuib.ttf'
SYMBOLS: str = 'C:/Windows/Fonts/seguisym.ttf'
LINE: float = 1.33
USUAL: int = 12
FONT_SIZE: int = 16
TITLE: tuple[int, bool] = (15, True)
SHARP: int = 200
s_Colour(name: str, alpha: int=255) -> tuple[int, int, int, int]
m_px(size: float) -> int
m_font(size: int=USUAL, bold: bool=False) -> int | str
m_line(size: int=USUAL) -> int
m_wide(text: str, size: int=USUAL, bold: bool=False) -> float
m_style(colours: dict[str, str], sizes: dict[str, tuple[float, ...]] | None=None) -> int | str
m_panel(parent: int | str, wide: int, high: int=-1, scrolls: bool=False) -> int
m_plain(parent: int | str, wide: int, high: int=-1) -> int
m_button(parent: int | str, text: str, on_press: Callable[[], Any], wide: int, high: int, size: int=11, pos: tuple[int, int] | None=None, colour: str='MUTED') -> int
m_bind(scale: float) -> bool
```
- `s_Colour`: Return a colour of MonitorTheme by its name, or one written as "#rrggbb".
- `m_px`: Return a length at 100 % in pixels of this screen.
- `m_font`: Return the font with letters of a size at 100 %; it is loaded once.
- `m_line`: Return how high a line with letters of a size is, in pixels of this screen.
- `m_wide`: Return how wide a text is, in pixels of this screen; needs no window.
- `m_style`: Return a look for single items: colours by Dear PyGui's names ("" is see-through).
- `m_panel`: Return a card with frame and room inside; wide and high in pixels, negative: up to.
- `m_plain`: Return a part of a window without frame, background and room inside.
- `m_button`: Return a plain button; wide and high are at 100 %, pos in pixels of its window.
- `m_bind`: Load the fonts for a scale and use the theme everywhere; replaces an earlier one.

**`SliderGroup`** (`tools/desktop_ui/slider_group/`): Follows the same rules as SplitSliders of today's window.

```python
LOCK: str = 'Lock'
LOCKED: str = 'Locked'
STUCK: str = 'Unlock another value: nothing can make room for this one.'
WIDE: int = 438
LOCK_WIDE: int = 50
LOCK_HIGH: int = 20
m_show(values: dict[str, float], anew: bool=False) -> bool
m_lock(name: str) -> bool
m_slide(name: str, value: float) -> bool
m_release() -> bool
```
- `m_show`: Show stored values, scaled to the sum; anew opens the locks.
- `m_lock`: Lock a value or open it again; returns whether it is locked now.
- `m_slide`: A slider is being moved: the others follow.
- `m_release`: The slider was let go: hand over the values; refused ones are put back.

**`RewardSliders`** (`tools/desktop_ui/reward_sliders/`): More goals never bring less, so a change moves the others when they are in its way.

```python
WIDE: int = 438
FIELD_WIDE: int = 76
BUTTON: tuple[int, int] = (215, 26)
m_show(rewards: GoalRewards) -> bool
m_slide(place: int, points: float) -> bool
m_release() -> bool
m_type(place: int, text: str) -> bool
m_take(rewards: GoalRewards) -> bool
```
- `m_show`: Show rewards in sliders and fields.
- `m_slide`: A slider is being moved, in whole steps; nothing is handed over yet.
- `m_release`: The slider was let go.
- `m_type`: Take a typed reward; one that cannot be used is put back.
- `m_take`: Hand over other rewards; refused ones are put back.

**`CurvePlot`** (`tools/desktop_ui/curve_plot/`): GoalCurve decides what is allowed, as in CurveEditor of today's window.

```python
LEFT: int = 0
RIGHT: int = 1
PLOT_HIGH: int = 296
FEW: int = 4
DASHES: int = 30
DOTS: tuple[int, int] = (8, 4)
WIDE: int = 560
SPACE: int = 6
m_show(curve: GoalCurve) -> bool
m_drag(place: int, way: float, worth: float) -> bool
m_release() -> bool
m_nearest(way: float, worth: float) -> int
m_click(button: int, way: float, worth: float) -> bool
m_add(way: float) -> bool
m_remove(place: int) -> bool
m_type(place: int, way: float, worth: float) -> str
```
- `m_show`: Show a stored curve, unless a point is held.
- `m_drag`: Move a point as far as GoalCurve allows.
- `m_release`: The point was let go.
- `m_nearest`: Return the point that can be moved at a place of the plot; 0 without one.
- `m_click`: Left on the line adds a point, right on a point removes it.
- `m_add`: Add a point on the line.
- `m_remove`: Remove a point; its neighbours are joined by a straight line.
- `m_type`: Take a typed point; returns why not, or an empty text.

**`CurveFields`** (`tools/desktop_ui/curve_fields/`): Says the same as CurveTable: left the points before the goal, right those beyond it.

```python
FIELD_WIDE: int = 64
BUTTON: int = 22
ROW: int = 25
STEPS: tuple[tuple[int, int, int], ...] = ((0, 84, 156), (0, 130, 202))
m_show(curve: GoalCurve) -> bool
m_set(place: int, part: int, text: str) -> bool
```
- `m_show`: Show a curve; fields are made anew only when points came or went.
- `m_set`: Take over a typed value; one that cannot be used is put back.

**`LineTable`** (`tools/desktop_ui/line_table/`): Takes the lines of PickList: (key, texts, tone); a key that begins with HEAD is a heading.

```python
m_show(lines: list[Line], picked: str='') -> bool
m_pick(key: str) -> bool
```
- `m_show`: Show the lines and mark the picked one; returns whether anything changed.
- `m_pick`: Pick a line; headings and the picked line itself change nothing.

**`NetworkDrawing`** (`tools/desktop_ui/network_drawing/`): Blue connections push up, orange ones push down, dashed ones hear the step before.

```python
REACH: int = 10
CLICK: int = 4
NEAREST: float = 1.0
FARTHEST: float = 12.0
WHEEL: float = 1.2
SMALLEST: float = 9.0
SETTLE_SECONDS: float = 0.25
VEIL: int = 190
SIZES: tuple[float, ...] = (6.0, 8.0, 9.0, 11.0)
m_show(view: dict[str, Any] | None, message: str='') -> bool
m_fit() -> bool
m_find(x: float, y: float) -> tuple[int, ...] | None
m_select(item: tuple[int, ...] | None) -> bool
m_zoom_at(steps: float, x: float, y: float) -> bool
m_move(x: float, y: float) -> bool
```
- `m_show`: Draw a network in the form that NetworkCanvas uses, or a message.
- `m_fit`: Use all the room of the parent, and place labels after a move; True for a change.
- `m_find`: Return the neuron or the connection at a place of the drawing.
- `m_select`: Show the weights of a neuron (id,) or a connection (source, target); None: of none.
- `m_zoom_at`: Zoom while the place under the mouse stays where it is.
- `m_move`: Put the drawing somewhere else; it always fills the whole area.

### The trial: `tools/viewer_trial/`

**`TrialPractice`** (`tools/viewer_trial/trial_practice/`): The copy lies beside the runs folder and is made anew whenever the trial opens.

```python
FOLDER: str = 'dpg_trial'
s_Begin(runs: Path) -> StudioSettings
```
- `s_Begin`: Copy the settings of the specialists into a folder of its own and return the copy.

**`TrialSource`** (`tools/viewer_trial/trial_source/`): Used by one thread only. A network is worked out once and kept while it is the same.

```python
m_read(column: str, picked: str) -> TrialNews
s_Generations(records: list[dict[str, Any]]) -> tuple[tuple[str, tuple[str, ...], str], ...]
```
- `m_read`: Return the trainings of a network, how far it is, and the picked training's best.
- `s_Generations`: Return the generations as GenerationTable lists them, the newest first.

**`TrialNews`** (`tools/viewer_trial/trial_news/`): Finished for drawing: nothing is worked out in the window's thread.

```python
m_column: str
m_picked: str
m_lines: tuple[tuple[str, tuple[str, ...], str], ...]
m_title: str = ''
m_message: str = ''
m_view: dict[str, Any] | None = None
m_mark: tuple[Any, ...] = ()
m_sounds: tuple[SoundNews, ...] = ()
m_facts: str = ''
m_generations: tuple[tuple[str, tuple[str, ...], str], ...] = ()
m_steps: tuple[dict[str, Any], ...] = ()
m_read_ms: float = 0.0
```

**`SoundNews`** (`tools/viewer_trial/sound_news/`): The texts of its card.

```python
m_points: str = ''
m_stage: str = ''
m_work: str = ''
m_tone: str = 'MUTED'
m_goal: str = ''
m_count: tuple[int, int] | None = None
```

**`SoundCard`** (`tools/viewer_trial/sound_card/`): Says the same as ModelCard of today's window, without its button: the trial only reads.

```python
HIGH: int = 108
EDGE: int = 12
ROUND: int = 10
POINTS: int = 16
BAR_HIGH: int = 6
LINES: tuple[int, ...] = (9, 33, 48, 64, 85)
m_fit(wide: int) -> bool
m_show(news: SoundNews | None, picked: bool) -> bool
```
- `m_fit`: Take another width.
- `m_show`: Show points, stage, work and goal; the picked card is lighter.

**`ModelsTrial`** (`tools/viewer_trial/models_trial/`): Laid out as ModelsPage: cards above; left the trainings, in the middle the network and the progress, right what is known. What is picked is read by another thread.

```python
LEFT_WIDE: int = 290
RIGHT_WIDE: int = 300
GAP: int = 10
CARD_GAP: int = 6
HEAD_HIGH: int = 42
FACTS_WIDE: int = 272
LISTED: tuple[tuple[str, int], ...] = (('Training', 0), ('Method', 58), ('Points', 58))
HINT: str = 'Wheel: zoom. Drag: move. Click: weights. Double click: all.'
m_fit() -> bool
m_open(column: str) -> bool
m_pick(key: str) -> bool
m_refresh(news: TrialNews) -> bool
```
- `m_fit`: Give everything that is drawn the room there is; True for a change.
- `m_open`: Show another of the six networks.
- `m_pick`: Show another training.
- `m_refresh`: Show what was read; news of what is not picked any more is left out.

**`EvaluationTrial`** (`tools/viewer_trial/evaluation_trial/`): The two ratings, one at a time. Nothing here reaches a training.

```python
LEFT_WIDE: int = 440
APART: int = 28
GOAL_HIGH: int = 26
GOAL_WIDE: int = 72
UNDO: tuple[tuple[str, bool], ...] = (('↶', True), ('↷', False))
m_goal(name: str, text: str) -> bool
m_turn(side: str) -> bool
s_State(settings: StudioSettings) -> dict[str, Any]
m_pick(kind: str) -> bool
m_undo(back: bool) -> bool
m_refresh(anew: bool=False) -> bool
```
- `m_goal`: Take a typed goal of the whole network; one that cannot be used is put back.
- `m_turn`: Show the split of the points or the rewards.
- `s_State`: Return what undo and redo can change.
- `m_pick`: Show the other rating.
- `m_undo`: Take the last change back, or do it again.
- `m_refresh`: Show the stored values; anew: of another rating.

**`TrialMeter`** (`tools/viewer_trial/trial_meter/`): What the line at the bottom shows: pictures, their time, processor and memory.

```python
OVER_SECONDS: float = 1.0
SLOWEST_SECONDS: float = 10.0
MEGABYTE: float = 1048576.0
m_add(picture_ms: float) -> bool
m_report() -> dict[str, float]
s_Memory() -> float
```
- `m_add`: Count a picture; True once a second, when there are new numbers.
- `m_report`: Return pictures a second, the slowest picture, the share of one core, and memory.
- `s_Memory`: Return the main memory in use by this program, in MB; 0 when it is not known.

**`ViewerTrial`** (`tools/viewer_trial/viewer_trial/`): Shows real trainings without changing them. It can neither start nor stop one.

```python
TITLE: str = 'Voice specialists - Dear PyGui trial'
RUNS: str = 'data/vad/fp1/runs'
CRASH: str = 'crash.log'
FOOT_HIGH: int = 32
HEAD_HIGH: int = 40
EDGE: tuple[int, int] = (20, 14)
MODELS: str = 'Models'
EVALUATION: str = 'Evaluation'
NOTE_RIGHT: int = 22
NOTE: str = 'Trial: it only reads the trainings; settings in it are a practice copy'
MAIN: str = 'trial_main'
m_run(run_folder: str, close_after_ms: int=0) -> int
s_Icon() -> str
m_turn(name: str) -> bool
m_keys(back: bool) -> bool
m_words() -> str
```
- `m_run`: Open it until it is closed; returns the exit code.
- `s_Icon`: Return the icon of today's window; empty without it.
- `m_turn`: Show one page; undo and redo belong to the settings only.
- `m_keys`: Ctrl+Z and Ctrl+Y on the page with settings.
- `m_words`: Return the line at the bottom.

No new enum. Used as they are: `GoalCurve`, `GoalRewards`, `PointScheme`, `Split_Move`, `Split_Fit`, `ChangeHistory`, `StudioSettings`, `ModelHistory`, `SpecialistRound` (reading only), `MonitorTheme` for the colours.

## 5. How it works

1. `GraphicsCard` chooses the card by its name: the NVIDIA card at first. In step T4 the AMD card in the processor is measured as well, because it would leave the NVIDIA card entirely to the training. The numbers decide.
2. `QuietStart` declares the program DPI aware and shows the window under the hook.
3. `BackgroundReader` calls `TrialSource.m_read` every 1.5 s in a second thread. That thread never touches a widget.
4. `DesktopLoop` takes the newest result, lets the page show it, and draws. With input or news it draws up to 60 pictures a second. After 2 s without either it falls to 5, later it only waits for input or news.
5. Controls report what is wanted to a method (`m_slide`, `m_drag`), never do work in the callback. Tests call the same methods.

## 6. Steps

| Step | Contents | Result |
|---|---|---|
| T1 | Dependency `dearpygui==2.3.1` for the training environment; `GraphicsCard`, `QuietStart`, `DesktopLoop`, `DesktopTheme` | An empty window that never disturbs. **Focus is tested first**: if this fails, nothing else is built |
| T2 | `BackgroundReader`, `TrialSource`, `LineTable`, `NetworkDrawing`, page Models | Real networks, while a training runs |
| T3 | `SliderGroup`, `CurvePlot`, page Evaluation, undo | The controls |
| T4 | `TrialMeter`, all measurements, you try it | Decision |

T1 to T3 were built in one go, in a folder of their own and at low priority, so that a training could run beside it. The code, the docs and the deck are committed separately.

## 7. Tests

- `tests/test_desktop_ui/test_quiet_start.py`, `test_does_not_activate`: The window is shown behind the others, another one stays active; later it can be used and closed like any other.
- `tests/test_desktop_ui/test_quiet_start.py`, `test_nothing_without_a_window`: Without a window nothing stays behind that could disturb.
- `tests/test_desktop_ui/test_graphics_card.py`, `test_never_software`: The emulated card is never chosen, also if it is asked for.
- `tests/test_desktop_ui/test_desktop_loop.py`, `test_rests_and_wakes`: Without news and input it rests; news from another thread is drawn at once.
- `tests/test_desktop_ui/test_desktop_loop.py`, `test_another_scale`: On a screen with another scale everything is made in that size.
- `tests/test_desktop_ui/test_background_reader.py`, `test_newest_only`: A slow window gets the newest result, not all of them.
- `tests/test_desktop_ui/test_controls.py`, `test_sliders_like_today`: The same moves give the same values as SplitSliders.
- `tests/test_desktop_ui/test_controls.py`, `test_curve_like_today`: Dragging, adding, removing and typing give the same curves as CurveEditor.
- `tests/test_desktop_ui/test_network_drawing.py`, `test_finds`: Clicks find neurons and connections; zoom and drag work.
- `tests/test_desktop_ui/test_viewer_trial.py`, `test_the_copy_is_made_anew`: Settings of the trial are a copy.
- `tests/test_desktop_ui/test_viewer_trial.py`, `test_reads_without_trainings`: It opens when there is no training yet.
- `tests/test_desktop_ui/test_viewer_trial.py`, `test_mouse_and_keys`: A script uses the controls with real window messages; no real file changes and no page scrolls.

The usual checks hold as well: ruff, pyrefly, architecture tests, docs.

## 8. Decisions in this plan

- **The trial is part of our viewer, not a toy.** A sample with a few buttons would only show what we already know.
- **Settings are a copy.** You can move everything without risk.
- **Version fixed at 2.3.1.** The framework is mostly maintained by one person; an update must not surprise us.
- **The class `CurvePlot` uses the chart of Dear PyGui**, so zoom and axes come with it.

## 9. Results so far

Measured 2026-12-26 on an invisible desktop, with a copy of real trainings. A hidden window rests 20 ms per picture, so pictures a second cannot be judged there; the processor time can.

| Question | Limit | Result |
|---|---|---|
| Takes the focus or the front | never | Never in the tests (4 attempts refused each time). **20 starts on the real desktop: open** |
| The graphics card draws | always | NVIDIA GeForce RTX 4070 Ti; the emulated card is never chosen |
| Pictures a second with 5,000 connections | at least 55 | 5.4 ms of processor time per picture, 6.8 ms while zooming, 9.2 ms with a picked neuron; 16.7 ms are allowed. **On a visible window: open** |
| Slowest picture | under 50 ms | **Not met at 5,000 connections:** 164 ms once when a network appears, 166 ms after a click. The largest network today has 399 connections |
| At rest | under 1 % of the processor, 2 % of the card | About 2 % of one core, far below 1 % of the whole processor. **Graphics card: open** |
| At rest beside a training, real desktop | as above | 1.7 % of one core, 0.4 % of the card, 169 MB (first version, 40 s) |
| Slows a training down | at most 2 % | **Open**; needs a training that you started |
| Sharp text | 100 to 200 % | 100, 150 and 200 % were drawn on the invisible desktop and everything fits. **125 % and a second screen: open** |
| No scrolling at 1240 x 760 | none | Met |
| Same values as today's controls | equal | Met |
| 8 hours open | under 50 MB more | Rises from about 205 to 416 MB in the first 30 s and then stays there for the 20 s measured, with and without reading. **8 hours: open** |
| Used by a script | every control | Met, with real mouse and key messages |
| Pleasant | your judgement | **First version: no** ("does not match the old one, the gui looks bad"). The second one is laid out after today's window: open |

### The second version

The first one used the controls of Dear PyGui as they come, and left out most of the page Models. The second one takes sizes, colours and places from today's window and was compared with pictures of it:

- The same heading, choices, slim sliders with round knobs, centred numbers, curve and panels.
- The cards of the six networks, the progress over all rounds, the facts and the generations.
- Not yet there, because it belongs to the translation: starting and stopping, the page Settings, the other tabs of "General and data", batches, population, the chart of the generations, "Best of generation", and the button "Prioritize".

A thin slider does not exist in Dear PyGui. `SlimSlider` lets its own slider work unseen and draws the look over it. The drawing has to be made after the slider, because the first of two controls at the same place gets the mouse.
