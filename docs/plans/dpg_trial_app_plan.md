# Plan: a trial application with Dear PyGui

Status: **waits for approval**, 2026-12-26. No code yet. Research: `docs/gui_research/dear_pygui.md`. The plan for the whole viewer, `docs/plans/dpg_viewer_translation_plan.md`, begins only if this trial passes.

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

What later applications need too goes to `tools/desktop_ui/`, the trial itself to `tools/viewer_trial/`. Nothing goes to `src/` before the trial has passed. Every class has its own directory, as `AGENTS.md` asks.

### Shared: `tools/desktop_ui/`

**`GraphicsCard`** (`tools/desktop_ui/graphics_card/`): Chooses the graphics card that draws; never the one that Windows emulates with the processor.

```python
SOFTWARE: str = "Microsoft Basic Render Driver"
s_Names() -> tuple[str, ...]
s_Choose(wanted: str = "") -> int
```
- `s_Names`: Return the graphics cards in the order that Dear PyGui counts them.
- `s_Choose`: Return the number of the wanted card, else of the one Windows prefers; an error if only the emulated one is left.

**`QuietStart`** (`tools/desktop_ui/quiet_start/`): Shows a window without taking the focus, with a Windows hook for its own thread.

```python
HOOK_CBT: int = 5
ACTIVATE: int = 5
s_Show(show: Callable[[], Any]) -> int
s_SetAware() -> float
```
- `s_Show`: Call show under the hook, put the window behind the others, return how many activations were refused.
- `s_SetAware`: Declare the program DPI aware and return the scale of the screen.

**`DesktopLoop`** (`tools/desktop_ui/desktop_loop/`): Owns the window and its thread; draws when there is something new.

```python
MOST_PICTURES: int = 60
CALM_PICTURES: int = 5
CALM_AFTER_SECONDS: float = 2.0
m_run(title: str, size: tuple[int, int], build: Callable[[], Any]) -> int
m_wake() -> bool
m_stop() -> bool
```
- `m_run`: Open the window quietly and draw until it is closed; returns the exit code.
- `m_wake`: Ask for a new picture, from any thread.
- `m_stop`: Close the window.

**`BackgroundReader`** (`tools/desktop_ui/background_reader/`): Reads in a second thread and hands over only the newest result.

```python
EVERY_SECONDS: float = 1.5
m_start(read: Callable[[], Any]) -> bool
m_newest() -> Any | None
m_stop() -> bool
```
- `m_start`: Begin to read again and again.
- `m_newest`: Return a result that was not handed over yet.
- `m_stop`: End the thread.

**`DesktopTheme`** (`tools/desktop_ui/desktop_theme/`): The colours, sizes and fonts of today, as a Dear PyGui theme.

```python
FONT_SIZE: int = 15
m_bind(scale: float) -> bool
s_Colour(name: str, alpha: int = 255) -> tuple[int, int, int, int]
```
- `m_bind`: Load the fonts for a scale and use the theme everywhere.
- `s_Colour`: Return a colour of MonitorTheme.

**`SliderGroup`** (`tools/desktop_ui/slider_group/`): Sliders whose sum stays the same, each with a lock.

```python
m_show(values: dict[str, float], anew: bool = False) -> bool
m_slide(name: str, value: float) -> bool
m_release() -> bool
m_lock(name: str) -> bool
```
- `m_show`: Show stored values.
- `m_slide`: Move one; the others follow by Split_Move.
- `m_release`: Hand over the values.
- `m_lock`: Lock a value or open it again.

**`CurvePlot`** (`tools/desktop_ui/curve_plot/`): A GoalCurve whose points can be dragged, added, removed and typed.

```python
m_show(curve: GoalCurve) -> bool
m_drag(place: int, way: float, worth: float) -> bool
m_add(way: float) -> bool
m_remove(place: int) -> bool
m_type(place: int, way: float, worth: float) -> str
```
- `m_show`: Show a stored curve.
- `m_drag`: Move a point as far as GoalCurve allows.
- `m_add`: Add a point on the line.
- `m_remove`: Remove a point.
- `m_type`: Take a typed point; returns why not.

**`LineTable`** (`tools/desktop_ui/line_table/`): A long list of which one line is picked.

```python
m_show(lines: list[tuple[str, tuple[str, ...], str]], picked: str = "") -> bool
m_pick(key: str) -> bool
```
- `m_show`: Show lines in the form that PickList uses.
- `m_pick`: Pick a line.

**`NetworkDrawing`** (`tools/desktop_ui/network_drawing/`): A network as neurons and connections, with zoom and picking.

```python
REACH: int = 10
m_show(view: dict[str, Any] | None, message: str = "") -> bool
m_find(x: float, y: float) -> tuple[int, ...] | None
m_select(item: tuple[int, ...] | None) -> bool
```
- `m_show`: Draw a network in the form that NetworkCanvas uses.
- `m_find`: Return the neuron or connection at a place.
- `m_select`: Show the weights of a neuron or a connection.

### The trial: `tools/viewer_trial/`

**`TrialPractice`** (`tools/viewer_trial/trial_practice/`): The settings that the trial may change: a copy, never the real ones.

```python
FOLDER: str = "dpg_trial"
m_begin(root: Path) -> StudioSettings
```
- `m_begin`: Copy the evaluation into a folder of its own and return it.

**`TrialSource`** (`tools/viewer_trial/trial_source/`): Reads the real trainings; it writes nothing.

```python
m_read(column: str, picked: str) -> TrialNews
```
- `m_read`: Return trainings, progress and the picked network.

**`TrialNews`** (`tools/viewer_trial/trial_news/`): What one reading found, finished for drawing.

```python
m_lines: tuple[tuple[str, tuple[str, ...], str], ...]
m_view: dict[str, Any] | None
m_progress: tuple[int, int] | None
m_read_ms: float
```


**`ModelsTrial`** (`tools/viewer_trial/models_trial/`): Page: the trainings of a sound, the network, the progress.

```python
m_refresh(news: TrialNews) -> bool
```
- `m_refresh`: Show what was read.

**`EvaluationTrial`** (`tools/viewer_trial/evaluation_trial/`): Page: split of the points, curve and rewards of the practice copy.

```python
m_refresh() -> bool
```
- `m_refresh`: Show the stored values.

**`TrialMeter`** (`tools/viewer_trial/trial_meter/`): Measures the trial while it runs.

```python
m_add(picture_ms: float) -> bool
m_report() -> dict[str, float]
```
- `m_add`: Count a picture.
- `m_report`: Return pictures a second, slowest picture, processor share and memory.

**`ViewerTrial`** (`tools/viewer_trial/viewer_trial/`): The trial application: both pages, undo, and the measured numbers at the bottom.

```python
m_run(run_folder: str, close_after_ms: int = 0) -> int
```
- `m_run`: Open it; returns the exit code.

No new enum. Used as they are: `GoalCurve`, `GoalRewards`, `PointScheme`, `Split_Move`, `Split_Fit`, `ChangeHistory`, `StudioSettings`, `ModelHistory`, `SpecialistRound` (reading only), `MonitorTheme` for the colours.

## 5. How it works

1. `GraphicsCard` chooses the card: the NVIDIA card at first. In step T4 the AMD card in the processor is measured as well, because it would leave the NVIDIA card entirely to the training. The numbers decide.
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

The code, the docs and the deck are committed separately after every step.

## 7. Tests

- `tests/test_desktop_ui/test_quiet_start.py`, `test_does_not_activate`: The window is shown and another one stays active.
- `tests/test_desktop_ui/test_quiet_start.py`, `test_can_be_activated_later`: A click works as usual after the start.
- `tests/test_desktop_ui/test_graphics_card.py`, `test_never_software`: The emulated card is never chosen, also if it is asked for.
- `tests/test_desktop_ui/test_desktop_loop.py`, `test_rests`: Without news and input at most 5 pictures a second are drawn.
- `tests/test_desktop_ui/test_desktop_loop.py`, `test_wakes`: News from another thread is on the screen with the next picture.
- `tests/test_desktop_ui/test_background_reader.py`, `test_newest_only`: A slow window gets the newest result, not all of them.
- `tests/test_desktop_ui/test_slider_group.py`, `test_like_today`: The same moves give the same values as SplitSliders.
- `tests/test_desktop_ui/test_curve_plot.py`, `test_like_today`: Dragging, adding, removing and typing give the same curves as CurveEditor.
- `tests/test_desktop_ui/test_network_drawing.py`, `test_finds`: Clicks find neurons and connections; the largest network is drawn whole.
- `tests/test_desktop_ui/test_viewer_trial.py`, `test_writes_nothing_real`: No file outside the practice folder changes.
- `tests/test_desktop_ui/test_viewer_trial.py`, `test_nothing_scrolls`: At 1240 x 760 no page has to scroll.
- `tests/test_desktop_ui/test_viewer_trial.py`, `test_mouse_and_keys`: A script uses every control with real window messages.

The usual checks hold as well: ruff, pyrefly, architecture tests, docs.

## 8. Decisions in this plan

- **The trial is part of our viewer, not a toy.** A sample with a few buttons would only show what we already know.
- **Settings are a copy.** You can move everything without risk.
- **Version fixed at 2.3.1.** The framework is mostly maintained by one person; an update must not surprise us.
- **The class `CurvePlot` uses the chart of Dear PyGui**, so zoom and axes come with it.
