# Manual: how to use Dear PyGui

First edition, 2026-12-27, for Dear PyGui 2.3.1 on Windows. For everybody who writes or changes a desktop window of this project. You need to know Python, but no other window library.

Every Python example is a complete program and was run for this edition. The numbers were measured on our computer. Why we chose Dear PyGui, and its sources, are in the dossier: `docs/gui_research/dear_pygui.md`.

**Contents**

1. [Where to begin](#1-where-to-begin)
2. [The first window](#2-the-first-window)
3. [Items, tags and parents](#3-items-tags-and-parents)
4. [Values and changes](#4-values-and-changes)
5. [Callbacks](#5-callbacks)
6. [Pictures and the loop](#6-pictures-and-the-loop)
7. [Layout](#7-layout)
8. [Colours, fonts and scaled screens](#8-colours-fonts-and-scaled-screens)
9. [Drawing, and reacting to the mouse](#9-drawing-and-reacting-to-the-mouse)
10. [Mouse, keys and text fields](#10-mouse-keys-and-text-fields)
11. [Charts](#11-charts)
12. [Tables](#12-tables)
13. [Images](#13-images)
14. [Slow work and threads](#14-slow-work-and-threads)
15. [A window of this project](#15-a-window-of-this-project)
16. [Pages written for customtkinter](#16-pages-written-for-customtkinter)
17. [Tests](#17-tests)
18. [Finding mistakes](#18-finding-mistakes)
19. [Problems and their causes](#19-problems-and-their-causes)
20. [Before you hand over a window](#20-before-you-hand-over-a-window)
21. [Not covered yet](#21-not-covered-yet)

## 1. Where to begin

| You want to | Use | Section |
|---|---|---|
| Learn, or try something out | Dear PyGui alone | 2 to 14 |
| Write a new window for this project | `DesktopLoop` from `tools/desktop_ui/` | 15 |
| Change a page of "Voice specialists" | The page in `tools/vad_training/`, written as for customtkinter | 16 |

Dear PyGui is in the training environment. Save an example as a file and start it from the project folder:

```powershell
$env:PYTHONPATH = "."
.venv-train\Scripts\python.exe example.py
```

The examples in sections 2 to 14 open their window in front of all others, because Dear PyGui does that by itself. Windows of this project must not (section 15). If somebody else is using the computer, run the examples on an invisible desktop (section 17).

## 2. The first window

```python
import dearpygui.dearpygui as dpg

dpg.create_context()                                   # 1. always first

with dpg.window(tag="main"):                           # 2. the contents
    dpg.add_text("Hello")
    dpg.add_button(label="Press me", callback=lambda: print("pressed"))

dpg.create_viewport(title="First window", width=500, height=300)  # 3. the window of Windows
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main", True)                   # "main" fills it

while dpg.is_dearpygui_running():                      # 4. one round is one picture
    dpg.render_dearpygui_frame()

dpg.destroy_context()                                  # 5. always last
```

Two things are called "window":

- The **viewport** is the window that Windows knows, with its title bar. There is exactly one for each program.
- A **window** (`dpg.window`) is an area inside the viewport. There can be many. The *primary* window fills the viewport and has no title bar.

You can write `dpg.start_dearpygui()` in place of the loop. We write the loop ourselves, because then we decide what happens between two pictures.

## 3. Items, tags and parents

Everything is an **item**: windows, buttons, lines of a drawing, themes, fonts. You make an item once, and it stays until you delete it. Every `add_...` function returns its number. Give an item a `tag` if you want to call it by a name.

An item needs a **parent**. Inside a `with` block that is the container of the block. Elsewhere you name it with `parent=`.

```python
import dearpygui.dearpygui as dpg

dpg.create_context()

with dpg.window(tag="main"):
    dpg.add_text("Models", tag="title")
    with dpg.group(tag="models"):          # a container that is not seen
        dpg.add_text("GRU 1")

dpg.add_text("GRU 2", parent="models")     # added later, from anywhere
first = dpg.get_item_children("models", 1)[0]
dpg.configure_item(first, color=(120, 200, 255))

if dpg.does_item_exist("models"):
    dpg.delete_item("models", children_only=True)   # empty it, but keep it
    dpg.add_text("no models", parent="models")

dpg.create_viewport(title="Items", width=500, height=300)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main", True)
while dpg.is_dearpygui_running():
    dpg.render_dearpygui_frame()
dpg.destroy_context()
```

`get_item_children` sorts children into four slots. Slot 1 holds the usual items, slot 2 those of drawings, slot 0 things like table columns, slot 3 items that can be dropped on.

What happens when something is wrong [measured]:

| Mistake | Result |
|---|---|
| A tag is used twice, there is no parent, or an option is misspelt | `SystemError: ... returned a result with an exception set`. The reason is in the exception before it, so read the whole traceback |
| `set_value` or `configure_item` for an item that does not exist | `Exception: [1005] ... Item not found` |
| `get_value` or `delete_item` for an item that does not exist | **No error.** You get `None` |

Keep tags in constants, so that a typing mistake is found by the type checker and not by a silent `None`.

## 4. Values and changes

Three functions do almost everything:

| Function | For |
|---|---|
| `get_value(item)` | What a control holds: the number of a slider, the text of a field |
| `set_value(item, value)` | Change that |
| `configure_item(item, ...)` | Change anything that you could give when the item was made: `label`, `show`, `enabled`, `color`, `width` |

```python
import dearpygui.dearpygui as dpg

dpg.create_context()


def follow(_sender: int, share: int) -> None:
    dpg.set_value("noise", 100 - share)
    dpg.configure_item("warning", show=share > 80)


with dpg.window(tag="main"):
    dpg.add_slider_int(label="Speech", tag="speech", default_value=60, callback=follow)
    dpg.add_slider_int(label="Noise", tag="noise", default_value=40, enabled=False)
    dpg.add_text("Very little noise is left.", tag="warning", show=False)

dpg.create_viewport(title="Values", width=500, height=300)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main", True)
while dpg.is_dearpygui_running():
    dpg.render_dearpygui_frame()
dpg.destroy_context()
```

- `set_value` does **not** call the callback of the item. Two controls can therefore change each other without an endless round.
- Give the right type. `set_value("speech", "abc")` raises an error **and sets the slider to 0** [measured].
- `source="speech"` makes a second control show the same value as the first one.
- Hiding (`show=False`) costs almost nothing. For pages that come back, hide and show them; do not delete and make them again.

## 5. Callbacks

A callback gets up to three arguments. It may take fewer:

| Argument | Meaning |
|---|---|
| `sender` | The number of the item. It is a number even if the item has a tag; `dpg.get_item_alias(sender)` gives the tag |
| `app_data` | The new value. `None` for a button |
| `user_data` | What you gave as `user_data=` |

```python
import dearpygui.dearpygui as dpg

dpg.create_context()
dpg.configure_app(manual_callback_management=True)     # callbacks wait until we call them


def choose(_sender: int, _value: None, name: str) -> None:
    dpg.set_value("chosen", f"Chosen: {name}")


with dpg.window(tag="main"):
    for model in ("GRU", "NEAT", "Hybrid"):
        dpg.add_button(label=model, callback=choose, user_data=model)
    dpg.add_text("Nothing chosen", tag="chosen")

dpg.create_viewport(title="Callbacks", width=500, height=300)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main", True)
while dpg.is_dearpygui_running():
    dpg.render_dearpygui_frame()
    dpg.run_callbacks(dpg.get_callback_queue())        # here, in this thread
dpg.destroy_context()
```

**Always set `manual_callback_management`.** Without it, callbacks run in a thread of Dear PyGui [measured]. They then change your data while your loop reads it. With it, everything happens in one thread, one thing after the other.

- An exception in a callback is only printed without this setting; the window goes on and looks as if nothing had happened. In a program without a console nobody sees it. With the setting it reaches your loop: catch it there and show it.
- `functools.partial` cannot be a callback under the usual setting: Dear PyGui looks for `__code__` and fails [measured]. Use a function, a method or a `lambda`.
- In a loop, give the changing value as `user_data`. A `lambda` would see only the last one.
- A callback should do little: note what was wanted, or call one method of a class that knows nothing about windows. Then that class can be tested without a window.

## 6. Pictures and the loop

Every call of `render_dearpygui_frame` draws the whole window once. Two consequences are easy to miss.

**Sizes are known only after the first picture.** Before it, `get_item_rect_size` returns `[0, 0]` [measured]. New items often need two or three pictures until everything has its place.

```python
import dearpygui.dearpygui as dpg

dpg.create_context()
with dpg.window(tag="main"):
    dpg.add_button(label="How large am I?", tag="button")
dpg.create_viewport(title="Pictures", width=500, height=300)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main", True)

print("before:", dpg.get_item_rect_size("button"))     # [0, 0]
for _ in range(3):
    dpg.render_dearpygui_frame()
print("after:", dpg.get_item_rect_size("button"))      # its real size

dpg.configure_app(wait_for_input=True)                 # rest until something happens
while dpg.is_dearpygui_running():
    dpg.render_dearpygui_frame()
dpg.destroy_context()
```

**Without a brake it draws all the time**, also when nothing changes. The graphics card then has less for trainings and games. `wait_for_input=True` is the simple brake: a picture is drawn only when there is input. News from a file or a thread is then not shown until the mouse moves. `DesktopLoop` solves both (section 15): up to 60 pictures a second while somebody uses the window, 5 when nothing happens, and one at once when there is news.

- **Never call `split_frame` in the thread that draws.** It waits for the next picture, which this thread would have to draw. The program hangs forever [measured].
- While somebody moves or resizes the window with the mouse, the drawing call does not return. Your loop stands still for that time.
- A covered or hidden window rests 20 ms in every picture. Measure speed by processor time, not by pictures per second.

## 7. Layout

Items go below each other. For everything else there are four tools:

| Tool | For |
|---|---|
| `group(horizontal=True)` | Items beside each other |
| `table(header_row=False)` | A grid: columns with fixed widths or shares of the rest |
| `child_window` | An area of its own size, with its own scrolling |
| `pos=(x, y)` | An exact place in the window |

A width of `-1` means "up to the right edge". `-100` means "leave 100 pixels free on the right". Heights work in the same way for child windows, tables and charts.

```python
import dearpygui.dearpygui as dpg

dpg.create_context()
with dpg.window(tag="main"):
    with dpg.group(horizontal=True):
        dpg.add_button(label="Start")
        dpg.add_button(label="Stop")

    with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchProp):
        dpg.add_table_column(width_fixed=True, init_width_or_weight=120)    # 120 pixels
        dpg.add_table_column(width_stretch=True, init_width_or_weight=2)    # two parts
        dpg.add_table_column(width_stretch=True, init_width_or_weight=1)    # one part
        with dpg.table_row():
            dpg.add_text("Speech")
            dpg.add_slider_int(width=-1)
            dpg.add_input_text(width=-1)

    with dpg.child_window(height=-40):                 # leaves 40 pixels below it
        dpg.add_text("fills the rest")
    dpg.add_text("status line")

dpg.create_viewport(title="Layout", width=600, height=400, min_width=400, min_height=300)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main", True)
while dpg.is_dearpygui_running():
    dpg.render_dearpygui_frame()
dpg.destroy_context()
```

- The size that you give to `create_viewport` includes the title bar and the edges. 500 × 400 left 484 × 361 for the contents [measured]. Read the real size with `get_viewport_client_width` and `get_viewport_client_height`.
- Settings pages of this project do not scroll. They must fit the smallest window; otherwise make tabs (`tab_bar`, `tab`). `get_y_scroll_max(area)` is above 0 when something does not fit, which makes a good test.

## 8. Colours, fonts and scaled screens

A **theme** holds colours and measures. It has components, one for each kind of item and state. `bind_theme` uses it everywhere, `bind_item_theme` for one item and all inside it.

```python
import dearpygui.dearpygui as dpg

FONT = "C:/Windows/Fonts/segoeui.ttf"

dpg.create_context()

with dpg.font_registry():
    usual, large = dpg.add_font(FONT, 16), dpg.add_font(FONT, 28)

with dpg.theme() as everywhere, dpg.theme_component(dpg.mvAll):
    dpg.add_theme_color(dpg.mvThemeCol_WindowBg, (24, 27, 33))
    dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 6)
    dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 16, 16)

with dpg.theme() as main_button:
    with dpg.theme_component(dpg.mvButton):
        dpg.add_theme_color(dpg.mvThemeCol_Button, (45, 110, 200))
        dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (65, 130, 220))
        dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (35, 95, 180))
    with dpg.theme_component(dpg.mvButton, enabled_state=False):
        for part in (dpg.mvThemeCol_Button, dpg.mvThemeCol_ButtonHovered,
                     dpg.mvThemeCol_ButtonActive):
            dpg.add_theme_color(part, (60, 60, 60))

with dpg.window(tag="main"):
    dpg.add_text("Voice specialists", tag="title")
    dpg.add_button(label="Start", tag="start")
    dpg.add_button(label="Not now", tag="off", enabled=False)

dpg.bind_theme(everywhere)
dpg.bind_font(usual)
dpg.bind_item_font("title", large)
dpg.bind_item_theme("start", main_button)
dpg.bind_item_theme("off", main_button)

dpg.create_viewport(title="Look", width=500, height=300)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main", True)
while dpg.is_dearpygui_running():
    dpg.render_dearpygui_frame()
dpg.destroy_context()
```

**Colours**

- A control that is switched off looks like any other until you give it colours with `enabled_state=False`.
- Colours are (red, green, blue, alpha) from 0 to 255.
- Things that you draw yourself do not change colour under the mouse. That is your work (section 9).

**Fonts**

- Use whole sizes. Fractions give blurry letters.
- The size is the height of a **line**, not of a letter. For letters that are as large as in tkinter, multiply its size by 1.33.
- Characters are loaded when they are needed. `add_font_range` does nothing any more and only warns.
- A sign that the font does not have is shown as "�". Segoe UI lacks ✓ and ♥, for example; Segoe UI Symbol (`seguisym.ttf`) has them. There is no automatic replacement, so draw that sign with the other font.
- **Never delete a font that was used in the last picture.** The program crashes in the next one. Keep it loaded.

**Scaled screens (125 %, 150 %)**

- Windows enlarges the finished picture unless the program says that it takes care of this itself. The result is blurry. Declare it **before** the window is made; `QuietStart.s_SetAware()` does this and returns the scale.
- After that everything is in real pixels. Multiply every size, also those of fonts, by the scale.
- When the window comes to a screen with another scale, make the contents again. `DesktopLoop` notices this and calls your function for it.

## 9. Drawing, and reacting to the mouse

What the ready-made controls cannot show, you draw: networks, cards, round buttons. A **drawlist** is an area for drawings. A **draw node** is a group inside it that you can empty, hide or move at once.

The parts of a drawing are not controls. They know nothing about the mouse: a circle has no "hovered" state and accepts no handlers [measured]. So **you** decide what lies under the mouse. You keep the places, look at the mouse before every picture, and draw again only when the answer changes.

```python
import math

import dearpygui.dearpygui as dpg

NEURONS = {"pitch": (100, 80), "breath": (100, 200), "voice": (320, 140)}
LINKS = [("pitch", "voice"), ("breath", "voice")]
RADIUS = 22

dpg.create_context()
with dpg.window(tag="main"):
    with dpg.drawlist(width=440, height=280, tag="drawing"):
        dpg.add_draw_node(tag="links")                 # made first, so it lies below
        dpg.add_draw_node(tag="neurons")
    dpg.add_text("", tag="name")


def under_mouse() -> str:
    """Return the neuron under the mouse, or an empty text."""
    if not dpg.is_item_hovered("drawing"):
        return ""
    mouse = dpg.get_drawing_mouse_pos()                # counted from the corner of the drawing
    return next((name for name, place in NEURONS.items()
                 if math.dist(place, mouse) <= RADIUS), "")


def draw(marked: str) -> None:
    """Draw everything again."""
    for node in ("links", "neurons"):
        dpg.delete_item(node, children_only=True)
    for start, end in LINKS:
        bright = marked in (start, end)
        dpg.draw_line(NEURONS[start], NEURONS[end], thickness=3 if bright else 1,
                      color=(120, 200, 255) if bright else (90, 95, 105), parent="links")
    for name, place in NEURONS.items():
        dpg.draw_circle(place, RADIUS, color=(0, 0, 0, 0), parent="neurons",
                        fill=(120, 200, 255) if name == marked else (60, 70, 90))
    dpg.set_value("name", marked)


dpg.create_viewport(title="Drawing", width=500, height=400)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main", True)

shown = None
while dpg.is_dearpygui_running():
    now = under_mouse()
    if now != shown:                                   # draw only when it looks different
        shown = now
        draw(now)
    dpg.render_dearpygui_frame()
dpg.destroy_context()
```

**What it costs** [measured, 5,000 lines]

| Step | Time |
|---|---|
| Delete all and draw them again | 21 ms |
| Change one end of each with `configure_item` | 7 ms |
| Move or enlarge a whole node with `apply_transform` | 0.02 ms |
| Hide a node | below 0.01 ms |

So use one node for each part that changes by itself. For moving and zooming, use `apply_transform(node, dpg.create_translation_matrix((x, y)))`, not new places.

**Good to know**

- `add_drawlist` ignores `pos`. To put a drawing at an exact place, put it into a `child_window` that has the place.
- What was made first lies below. This holds for nodes and inside a node.
- `add_viewport_drawlist(front=True)` draws above everything. Use it for open lists and tips of your own.
- Compare only places that are counted from the same corner. `get_drawing_mouse_pos` counts from the drawing. `get_mouse_pos(local=False)` and `get_item_rect_min` count from the viewport. `get_mouse_pos()` counts from the window below its title bar.
- For text in the middle of something you need its width. `dpg.get_text_size` knows it only after the first picture. `PageFonts.m_wide` in `tools/page_ui/` measures with the font file and works at any time.
- Dear PyGui always shows an arrow as mouse pointer over drawings. `PagePointer` in `tools/page_ui/` shows the hand.

## 10. Mouse, keys and text fields

There are two kinds of **handlers**:

- `handler_registry`: for the whole program, such as Ctrl+Z.
- `item_handler_registry`: for the items that you bind it to, such as "the mouse is over this button".

```python
import dearpygui.dearpygui as dpg

dpg.create_context()
dpg.configure_app(manual_callback_management=True)


def undo() -> None:
    if dpg.is_key_down(dpg.mvKey_LControl) or dpg.is_key_down(dpg.mvKey_RControl):
        dpg.set_value("news", "Undo")


def finished(_sender: int, field: int | str) -> None:
    dpg.set_value("news", f"Counts now: {dpg.get_value(field)}")


with dpg.window(tag="main"):
    dpg.add_input_text(label="Name", tag="field", no_undo_redo=True)
    dpg.add_slider_int(label="Weight", tag="slider")
    dpg.add_text("", tag="news")

with dpg.handler_registry():
    dpg.add_key_press_handler(dpg.mvKey_Z, callback=undo)

with dpg.item_handler_registry(tag="when finished"):
    dpg.add_item_deactivated_after_edit_handler(callback=finished)
for control in ("field", "slider"):
    dpg.bind_item_handler_registry(control, "when finished")

with dpg.tooltip("slider"):
    dpg.add_text("Shown while the mouse rests on the slider")

dpg.create_viewport(title="Input", width=500, height=300)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main", True)
while dpg.is_dearpygui_running():
    dpg.render_dearpygui_frame()
    dpg.run_callbacks(dpg.get_callback_queue())
dpg.destroy_context()
```

- The callback of a text field comes with **every letter**, that of a slider with every movement. `deactivated_after_edit` comes once, when the field is left or the mouse is released, and only if something changed. This is where a setting is saved.
- A hover handler is called in **every picture** while the mouse is there, not once. For "came" and "left", remember the last state yourself, as in section 9.
- While somebody types in a field, `set_value` for that field does not hold: the field writes its own text back [measured]. Change it when the field has been left. Our `PageEntry` writes the text again for three pictures.
- Text fields have an undo of their own. Turn it off with `no_undo_redo=True` if the page has one.
- Never use the file dialog of Dear PyGui. It is reported to crash on folders without access and on some names. Use the one of Windows.

## 11. Charts

```python
import dearpygui.dearpygui as dpg

ROUNDS = [0.0, 1.0, 2.0, 3.0]
RATING = [71.0, 78.0, 82.5, 84.0]

dpg.create_context()
with dpg.window(tag="main"):
    with dpg.plot(label="Rating", width=-1, height=-1):
        dpg.add_plot_legend()
        dpg.add_plot_axis(dpg.mvXAxis, label="Round", tag="rounds")
        with dpg.plot_axis(dpg.mvYAxis, label="Points", tag="points"):
            dpg.add_line_series(ROUNDS, RATING, label="GRU", tag="gru")

ROUNDS.append(4.0)                                     # a new result
RATING.append(85.1)
dpg.set_value("gru", [ROUNDS, RATING])
dpg.fit_axis_data("rounds")
dpg.fit_axis_data("points")

dpg.create_viewport(title="Chart", width=700, height=450)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main", True)
while dpg.is_dearpygui_running():
    dpg.render_dearpygui_frame()
dpg.destroy_context()
```

- Moving with the mouse, zooming with the wheel and fitting with a double click work by themselves.
- The axes do **not** follow new data. Call `fit_axis_data`, or hold a range with `set_axis_limits(axis, low, high)`. `set_axis_limits_auto(axis)` lets it go again.
- Give plain lists, both of the same length and never empty. Lists of different lengths raise **no** error [measured]. Empty lists and numpy arrays are reported to crash in some kinds of charts, without a Python error. Let one function of yours hand over all data and check it there.
- Points that can be dragged: `add_drag_point`, with a callback.

## 12. Tables

```python
import dearpygui.dearpygui as dpg

dpg.create_context()


def picked(sender: int, _on: bool, row: int) -> None:
    dpg.set_value(sender, False)                       # the line is marked by us, not by the cell
    dpg.set_value("news", f"Row {row}")


with dpg.window(tag="main"):
    dpg.add_text("", tag="news")
    with dpg.table(header_row=True, clipper=True, scrollY=True, height=-1, freeze_rows=1,
                   row_background=True, policy=dpg.mvTable_SizingStretchProp):
        dpg.add_table_column(label="Model")
        dpg.add_table_column(label="Rating")
        for row in range(2000):
            with dpg.table_row():
                dpg.add_selectable(label=f"Model {row}", span_columns=True, callback=picked,
                                   user_data=row)
                dpg.add_text(f"{50 + row % 40}")

dpg.create_viewport(title="Table", width=500, height=400)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main", True)
while dpg.is_dearpygui_running():
    dpg.render_dearpygui_frame()
dpg.destroy_context()
```

- `clipper=True` draws only the lines that are seen. 4,096 lines then cost about 0.5 ms for each picture. All rows must have the same height.
- `freeze_rows=1` keeps the head in place. It needs `scrollY=True`.
- `sortable=True` only draws the arrows. Sorting is your work, in the callback of the table.

## 13. Images

An image needs a **texture**: its pixels on the graphics card.

```python
import dearpygui.dearpygui as dpg
import numpy as np

SIDE = 256

dpg.create_context()
pixels = np.ones((SIDE, SIDE, 4), np.float32)          # red, green, blue, alpha from 0 to 1
pixels[:, :, 0] = np.linspace(0.0, 1.0, SIDE)

with dpg.texture_registry():
    dpg.add_raw_texture(SIDE, SIDE, pixels, format=dpg.mvFormat_Float_rgba, tag="pixels")
with dpg.window(tag="main"):
    dpg.add_image("pixels")

pixels[:, :, 1] = 0.3                                  # changes the image, no call needed

dpg.create_viewport(title="Image", width=400, height=350)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main", True)
while dpg.is_dearpygui_running():
    dpg.render_dearpygui_frame()
dpg.destroy_context()
```

- `add_raw_texture` for images that change, such as a spectrogram: handing over 512 × 512 pixels takes 0.04 ms, with `add_dynamic_texture` and a list 23 ms [measured]. It does not check the size or type of your array. The array must stay alive, be `float32` and have exactly width × height × 4 values.
- `add_static_texture` for images that never change. `load_image(file)` returns width, height, channels and pixels.
- Lines and texts belong into a drawing (section 9), not into an image: they stay sharp in every size.

## 14. Slow work and threads

At 60 pictures a second there are 16.7 ms for each. If reading a file takes 200 ms, the window stands still for 12 pictures. So slow work goes to another thread, and that thread hands over **finished results**. Only the thread of the window touches Dear PyGui.

```python
import queue
import threading
import time

import dearpygui.dearpygui as dpg

results: queue.Queue[str] = queue.Queue()


def read() -> None:
    """Runs in its own thread and never calls Dear PyGui."""
    for step in range(1, 4):
        time.sleep(0.2)                                # stands for a slow file
        results.put(f"{step} of 3 files read")


dpg.create_context()
with dpg.window(tag="main"):
    dpg.add_text("Reading ...", tag="state")
dpg.create_viewport(title="Threads", width=500, height=300)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main", True)

threading.Thread(target=read, daemon=True).start()
while dpg.is_dearpygui_running():
    while not results.empty():
        dpg.set_value("state", results.get())
    dpg.render_dearpygui_frame()
dpg.destroy_context()
```

Dear PyGui protects single calls with a lock, so calls from several threads do not crash at once: 3 threads with 3,000 changes each passed. But another thread can still see a page that is half made. One thread for the window is the simpler rule.

Trainings are always processes of their own. A crash of the window then never ends one.

## 15. A window of this project

Windows of this project have rules that Dear PyGui does not know: they never take the focus or come to the front, they use a real graphics card, they are sharp on scaled screens, and they rest when nothing happens. Four classes in `tools/desktop_ui/` do this. **Do not write your own loop.**

| Class | Does |
|---|---|
| `DesktopLoop` | Opens the window, draws, rests, calls the callbacks, closes |
| `DesktopTheme` | Colours, the usual font, sizes for the scale |
| `QuietStart` | Shows a window without activating it |
| `GraphicsCard` | Chooses the card by its name, never the one emulated on the processor |

```python
import dearpygui.dearpygui as dpg

from tools.desktop_ui.desktop_loop import DesktopLoop


class CounterWindow:
    """Counts the presses of a button."""

    def __init__(self) -> None:
        self.m_loop = DesktopLoop(look=self.m_look, problem=print)
        self.m_count = 0
        self.m_shown = -1

    def m_build(self) -> bool:
        """Make the contents; called again when the window comes to a screen with another scale."""
        if dpg.does_item_exist("main"):
            dpg.delete_item("main")
        with dpg.window(tag="main"):
            dpg.add_button(label="Count", callback=self.m_press,
                           width=self.m_loop.m_theme.m_px(120))
            dpg.add_text("", tag="count")
        dpg.set_primary_window("main", True)
        self.m_shown = -1
        return True

    def m_press(self) -> None:
        """Change the state only; m_look shows it."""
        self.m_count += 1

    def m_look(self) -> bool:
        """Called before every picture; returns whether something changed."""
        if self.m_count == self.m_shown:
            return False
        self.m_shown = self.m_count
        dpg.set_value("count", f"{self.m_count} times")
        return True


if __name__ == "__main__":
    window = CounterWindow()
    raise SystemExit(window.m_loop.m_run("Counter", (400, 300), window.m_build, least=(300, 200)))
```

The example is short on purpose. Code for the repository also follows `AGENTS.md`: one class in its own folder, `try`/`except`/`finally`, no fixed values in the middle of the code.

How `DesktopLoop` is used:

- `m_run(title, size, build)` returns when the window is closed. Sizes are for 100 %; it calculates the rest.
- `build` makes everything and must be able to do it again. Size everything with `m_theme.m_px(...)`.
- `look` runs before every picture. Keep it fast when nothing has changed.
- `m_wake()` asks for a new picture and `m_stop()` closes the window. These two, and nothing else, may be called from other threads.
- `problem` gets the text of an error in a callback; the window goes on.
- Colours come from `DesktopTheme.s_Colour("TEXT")`, never as numbers in a page.

**Do not call these on an open window:** `set_viewport_pos`, `set_viewport_width`, `set_viewport_height` and `show_viewport`. They bring it to the front. `m_fit` and `QuietStart.s_Resize` change the size without that.

**The start file.** Copy `tools/voice_specialists/voice_specialists.cmd`. It starts at lower priority and without a console, and it clears `CUDA_VISIBLE_DEVICES` and `OMP_NUM_THREADS`. A window passes its environment on to the trainings that it starts, so a forgotten value there once put a training on the processor for 13 hours.

**The look.** The controls of Dear PyGui look coarse beside ours: thick sliders, numbers on the left, one font size. If a window replaces an older one, take sizes and colours from the old one and compare pictures of both **before** you show it. Two trials were refused because this was not done.

## 16. Pages written for customtkinter

The pages of "Voice specialists" are written for customtkinter and run unchanged on Dear PyGui. `tools/page_ui/` offers the same classes and draws them with the graphics card:

```python
from tools.page_ui.page_modules import PageModules

PageModules.s_Install()                                # before customtkinter is imported

import customtkinter as ctk  # noqa: E402

window = ctk.CTk()
window.title("A page")
window.geometry("400x200")
label = ctk.CTkLabel(window, text="Not pressed")
label.grid(row=0, column=0, padx=20, pady=20)
ctk.CTkButton(window, text="Press", command=lambda: label.configure(text="Pressed")).grid(
    row=1, column=0, padx=20)
window.mainloop()
```

| Question | Answer |
|---|---|
| When do I use it? | For pages that exist. New windows use section 15 |
| How do I change a page? | In `tools/vad_training/`, as before. The change appears in the old and in the new window |
| Which parts are there? | Those that our pages use: `PageModules.PARTS` lists them. It is not all of customtkinter |
| Something is missing | Add it to the class in `tools/page_ui/` and test it in `tests/test_page_ui/` |
| What does it hold for? | The whole process, from `s_Install` on. Never load the real tkinter window beside it: both in one thread crash |

How it works, in five steps before every picture (`PageWindow.m_look`): follow the mouse; run what is due; give every part its place if something changed; draw only the parts that look different; set the mouse pointer. If you write controls of your own, take this order over.

What was needed until the copy matched the original:

- tkinter measures text in whole pixels with the size of the letter. `PageFonts` does the same with the font file. Guessing from the font of Dear PyGui was up to 6 pixels wrong.
- tkinter breaks a line unless the **space after** the word fits too.
- Texts are drawn as whole lines. Word by word gives uneven spaces.
- Places are whole pixels. Half pixels blur edges.

## 17. Tests

Dear PyGui has no tool for tests. What we use:

1. **Without a window.** Keep rules and numbers in classes that know nothing of Dear PyGui. Most tests belong here.
2. **With a window that nobody sees.** Windows can hold a second desktop that is not shown. A window there takes no focus and covers nothing.
3. **With a script as user.** `DesktopScript` in `tests/support/` sends messages for the mouse and the keys to the window. The real mouse is not touched.

```python
from collections.abc import Iterator

import dearpygui.dearpygui as dpg

from tests.support.desktop_script import DesktopScript
from tests.support.page_layer import PageLayer
from tools.desktop_ui.desktop_loop import DesktopLoop

PageLayer.s_Hide()                                     # first of all: the invisible desktop

presses: list[str] = []
loop = DesktopLoop()


def build() -> bool:
    with dpg.window(tag="main", width=280, height=200):
        dpg.add_button(label="Press", tag="button", callback=lambda: presses.append("yes"))
    return True


def steps(script: DesktopScript) -> Iterator[None]:
    yield                                              # each yield lets one picture pass
    yield from script.m_mouse(script.m_point("button"))


script = DesktopScript(loop, steps)
loop.m_run("test", (300, 260), build)
script.m_check()                                       # raises what went wrong in the steps
assert presses == ["yes"]
print("passed")
```

- Give each test file a process of its own. A crash in C++ ends the whole process.
- `PageLayer.s_Run(file)` runs a test file with the pages of section 16 in such a process.
- `s_Hide` moves one thread. A program that opens windows in other threads needs the whole process there (`STARTUPINFO.lpDesktop`).
- Windows reports that the real mouse is elsewhere, and hover ends. `DesktopScript` drops this message. Scripts of your own must do so too.
- **Pictures:** `dpg.output_frame_buffer("shot.png")` saves the window as a file with one of the next pictures, also on the invisible desktop. Compare it with the picture that you want.
- Test hover, dragging, typing, the smallest size and another scale. These are the places where our windows had faults.

## 18. Finding mistakes

| Tool | Shows |
|---|---|
| `dpg.show_item_registry()` | All items and their parents |
| `dpg.show_style_editor()` | Colours and measures, to try out |
| `dpg.show_metrics()` | Time for each picture |
| `dpg.show_font_manager()` | Loaded fonts |
| `dpg.get_item_configuration(item)` | All options of an item |
| `dpg.get_item_state(item)` | Hovered, active, visible, place and size |
| `demo.show_demo()` from `dearpygui.demo` | Every control, with its code in `demo.py` |

The options of every function are in its description in the editor, or with `help(dpg.add_button)`.

If the program ends without a Python error, start it with `python -X faulthandler example.py`. That shows the Python line that was running. Usual causes: a deleted font, a context that is already destroyed, empty chart data, an array for a raw texture that is too small or gone.

## 19. Problems and their causes

| You see | Cause | Do |
|---|---|---|
| `SystemError: ... with an exception set` | Tag used twice, no parent, misspelt option | Read the exception before it |
| Nothing happens, no error | `get_value` or `delete_item` with a wrong tag; or an error in a callback that was only printed | Constants for tags; `manual_callback_management` |
| A slider jumps to 0 | `set_value` got the wrong type | Convert first |
| All sizes are 0 | No picture was drawn yet | Draw 2 or 3 first |
| The program hangs | `split_frame` in the thread that draws | Wait with your own count of pictures |
| Data changes while it is read | Callbacks run in another thread | `manual_callback_management` |
| Hover does nothing on a drawing | Drawn parts do not know the mouse | Decide it yourself (section 9) |
| A hover callback comes endlessly | It is called in every picture | Remember the last state |
| Drawings are below each other | `add_drawlist` ignores `pos` | A `child_window` with `pos` |
| Text and edges are blurry | The scale of the screen, a font size with a fraction, half pixels | Section 8 |
| "�" in a text | The font lacks the sign | Another font for this sign |
| Crash after changing fonts | A used font was deleted | Keep it loaded |
| Crash after `destroy_context` when the program goes on | The window is still open and gets messages | `QuietStart.s_Close`; `DesktopLoop` does it |
| The chart does not show new data | The axes do not follow | `fit_axis_data` |
| The window comes to the front | `show_viewport` or `set_viewport_...` | Section 15 |
| High load while nothing happens | A loop without a brake | `DesktopLoop`, or `wait_for_input` |
| It is slow, but only sometimes | A new drawing of everything, or slow work in the loop | One node for each part; a thread |
| A training or a game becomes slow | The window draws too often, or on the wrong card | `DesktopLoop`, `GraphicsCard` |

## 20. Before you hand over a window

- [ ] It opens behind the others, without taking the focus.
- [ ] A picture of it was compared with the design or the old window.
- [ ] Hover, pressed, chosen and switched off: every control shows each of its states.
- [ ] The smallest size shows everything, without scrolling on settings pages.
- [ ] It was tried at 100 % and 150 %, and moved between the two.
- [ ] Text fields count when they are left, and Undo works.
- [ ] An error in a callback is shown to somebody.
- [ ] At rest it uses a few percent of one core at most.
- [ ] Closing it leaves no process behind and stops no training.
- [ ] The tests pass on the invisible desktop.

## 21. Not covered yet

This is the first edition. These parts are missing because we have not used them ourselves yet:

- The node editor, which the graph of the main application would need.
- Docking and saved window layouts.
- Drag and drop between items.
- Packing a window into an installer.
- Linux and macOS. `QuietStart`, `PagePointer` and the pause of `DesktopLoop` are for Windows only.
- A new version of Dear PyGui. Ours is fixed at 2.3.1. Before a change, run the tests of the windows and the examples of this manual again.
