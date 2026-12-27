# Plan: "Voice specialists" in Dear PyGui

Status: **built 2026-12-26, judged "very good" at first use 2026-12-27, the only "Voice specialists" window since then**. Start it with `tools/voice_specialists/voice_specialists.cmd`. Research: `docs/gui_research/dear_pygui.md`. Manual: `docs/manuals/dear_pygui_manual.md`.

## 1. The way chosen

Two versions of a trial application were refused: they looked different, left out pages, and did not react to the mouse as the window does. Your condition is a one-to-one copy.

So the pages in `tools/vad_training/` are not written again. They run as they are. What is new is the layer below them: classes that offer what the pages use of customtkinter, tkinter and PIL, and draw it with Dear PyGui on the graphics card.

- Every page, button, rule, text and reaction to the mouse is the same code as in the old window.
- Trainings are processes of their own. They never load the new layer.
- The old window is gone (2026-12-27): its start file and the command `studio` were removed. The pages stay, because they are what the new window shows.

## 2. Classes

Signatures are in the plan tab of the deck (`docs/deck_data/plans/m13_dpg_viewer.json`), made from the code.

### The window without its contents: `tools/desktop_ui/`

| Class | What it does |
|---|---|
| `GraphicsCard` | Never the card that Windows emulates with the processor: GpuAdapterProbe leaves it out. |
| `QuietStart` | Dear PyGui activates its window when it shows it, and has no option against that. |
| `DesktopLoop` | Draws up to MOST_PICTURES a second while somebody uses the window, a few pictures when there is news, and CALM_PICTURES otherwise: the card belongs to trainings and games. |
| `DesktopTheme` | What holds for a whole window. Sizes are for 100 % and grow with the screen's scale. |

### What the pages ask for: `tools/page_ui/`

| Class | What it does |
|---|---|
| `PageModules` | Stands in for customtkinter, tkinter and the drawing of PIL in this process. |
| `PageWindow` | Between two pictures it deals with the mouse, the keys and the time, gives every part its place again when something changed, and draws only what looks different. |
| `PageFrame` | Can have a colour, an edge and round corners. |
| `PageLabel` | Lines break at wraplength and where the text says so. |
| `PageButton` | Calls its command when the mouse is released over it. It has another colour under the mouse, and shows its own again for a moment when it was pressed. |
| `PageSegments` | Every choice has its own colour under the mouse. |
| `PageSwitch` | A press anywhere on it turns it on or off. |
| `PageSlider` | The knob goes where the mouse is while it is held. The wheel does not move it: a page learns of a new value when the mouse is released, and a turned wheel has no such end. |
| `PageBar` | A thin bar that fills from the left. |
| `PageEntry` | The frame is drawn here; the text is a field of Dear PyGui, which knows how to type. |
| `PageMenu` | The list lies above everything else until something is picked or pressed elsewhere. |
| `PageScrollBar` | Calls its command with ("moveto", share), as tkinter's lists expect it. |
| `PageScrollFrame` | What is put into it lies in a part that moves. The bar and that part are known to the pages under the names that customtkinter has for them. |
| `PageList` | Lines have a name (iid), texts and tags; one of them can be selected. |
| `PageStyle` | One table for all windows, by the name of a style. |
| `PageCanvas` | Unlike the parts of customtkinter its sizes are in pixels. |

### How it is done: `tools/page_ui/`

| Class | What it does |
|---|---|
| `PagePart` | Options, events, and calls for later, used like a widget of customtkinter. |
| `PageWidget` | A box in the tree of a page. It has a grid for those inside, as in tkinter; places and sizes of boxes are in pixels of the window. |
| `PageGrid` | A rule of a row or column has weight, minsize and uniform. Sizes are in pixels. |
| `PageSurface` | One Dear PyGui drawing; the parts of the pages get a node in it each. |
| `PageBrush` | All places are in pixels from a corner that is given at the start. |
| `PageFonts` | Sizes are those of the letters in pixels, as tkinter counts them. |
| `PageColours` | Understands what the pages write: "#rrggbb", "gray41", "transparent" and tuples. |
| `PageEvent` | The same names as in tkinter's events, which the pages read. |
| `PageMouse` | While a button is held, everything goes to the part that it was pressed on. |
| `PagePointer` | Dear PyGui always answers with an arrow when Windows asks for the pointer. So the question is answered here; every other message goes on to Dear PyGui. |
| `PageClock` | Those without a time are done as soon as all that happened is dealt with. |

### Drawings made with PIL: `tools/page_ui/`

| Class | What it does |
|---|---|
| `DrawnPicture` | Used by the pages like an image of PIL. Only when somebody asks for its pixels is it really painted, by PIL and as it always was. |
| `DrawnBrush` | Used by the pages like PIL.ImageDraw.Draw: line, text, ellipse and all others. |
| `DrawnFont` | Used by the pages like a font of PIL. |
| `PicturePlayer` | Has a method for every step that the pages use, with the arguments of PIL. |

### The start: `tools/voice_specialists/`

| Class | What it does |
|---|---|
| `VoiceSpecialists` | Shows the pages of tools/vad_training as they are; only what draws them is another. |

## 3. How it works

1. `VoiceSpecialists` calls `PageModules.s_Install` before the first page is imported. From then on `import customtkinter` gives the new classes, in this process only.
2. A page places its parts in rows and columns as before. `PageGrid` calculates their sizes by the rules of tkinter.
3. Before every picture the window looks at the mouse, runs what is due, places what changed and draws only those parts again.
4. The pages paint networks and charts with PIL. `DrawnPicture` keeps the steps (line, circle, text) and does not paint them; `PicturePlayer` repeats them on the graphics card. Only when a page asks for the pixels is it painted.
5. Fields for text are those of Dear PyGui. Everything else is drawn by us.
6. When nothing happens, the window draws 5 pictures a second.

## 4. Results

Measured 2026-12-26 on an invisible desktop with a copy of real trainings.

| Question | Result |
|---|---|
| Same look | All pages compared with pictures of the old window at 1240 x 760. Places and sizes agree to about 1 pixel |
| Same behaviour | 11 test files of the old window pass on the new one |
| Mouse | Hover, hand, clicks, dragging of neurons, sliders and curve points tested with real mouse messages |
| Opening a page | 13 to 105 ms |
| Network with 397 connections under the mouse | 18 ms, at most 53 ms |
| At rest | 3 % of one core |
| Another screen (100 to 150 %) and back | Sizes grow by one and a half and return exactly |
| Files that change by opening it | Only `window.json`, where it keeps the open tab |

## 5. Known differences

- The mouse wheel does not move sliders. In the old window it changed the number that is shown, but not the setting.
- Long grey texts (size 11) are about 1 % longer, because Dear PyGui spaces these letters a little wider.
- Letters are smoothed in grey, those of the old window by Windows.
- The older training window (evolution monitor) is not covered. It uses another way of placing its parts.

## 6. Rules

- Opening a window starts no training. Only the button does.
- A page that needs something new of customtkinter needs it in `tools/page_ui/` too; `tests/test_page_ui/` shows it.
- customtkinter stays installed: the older evolution monitor still opens with it, and tests compare with it.

## 7. Open

1. 8 hours open beside a training, and whether it slows one down.
2. Whether the older evolution monitor (command `monitor`) goes too, or moves to Dear PyGui.
