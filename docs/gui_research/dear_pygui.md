# Dossier: Dear PyGui for the desktop applications

Status: proven with a whole window, updated 2026-12-27. Version examined: 2.3.1 (2026-05-01). Dear PyGui is the chosen framework for all Python desktop applications of this project (user, 2026-12-26). "Voice specialists" runs on it as a full copy, and the user finds it very good (2026-12-27).

This dossier says what we know about Dear PyGui and how we know it. How to work with it is in the manual: `docs/manuals/dear_pygui_manual.md`.

Marks: **[S]** from a source below, **[M]** measured here, **[C]** read in its source code, **[J]** our judgement.

## 1. Verdict

It fits, and the finished window confirms it. Drawing is its strength: a network with 397 connections follows the mouse in 18 ms.

What the first research expected, and how it went:

| Expected work | Result |
|---|---|
| Start without taking the focus | Solved, also checked on the real desktop (section 4) |
| Sharp display on scaled screens | Solved: sizes and fonts follow the scale of the screen (section 6) |
| Looks of rows and forms | **Underestimated.** Its own controls were refused twice for their look. Only its text fields are left; everything else is drawn by our own classes (section 8) |

Two things it does not have: screen reader support, and more than one window of the operating system per program.

## 2. What it is

- Python functions around Dear ImGui (C++), with ImPlot for charts and ImNodes for node graphs. The graphics card draws, on Windows through DirectX 11 [S1].
- The program describes widgets once and they stay, as in other frameworks. Dear ImGui underneath draws everything anew for every picture [S1].
- MIT licence, no further Python packages needed, 5.4 MB installed [S2, M].
- Ready builds for Python 3.8 to 3.14 on Windows, Linux and macOS (Apple processors only since 2.2) [S2, S3]. There is none for 3.15 yet; the change is made in the repository but not released. Our tests on 3.15 are optional, so this blocks nothing.
- State of the project: 15,700 stars, 302 open issues, last change 2026-12-19. Releases 2.2, 2.3 and 2.3.1 came in 2026 and fixed old thread and crash problems [S3, S4]. Almost all work since May is by one person [S4]. That is the largest long-term risk.

## 3. What was measured

### Dear PyGui alone

Windows 11, Python 3.12, on an invisible desktop. The program therefore drew nothing on a screen: the times are the processor's part only.

| Test | Result |
|---|---|
| Import | 33 ms |
| Window with 34,243 widgets (4,096 table rows, 5,000 lines, 40,000 chart points) until the first picture | 365 ms |
| Processor time per picture: form with 60 rows | about 0.5 ms |
| ... table of 4,096 rows with 6 columns | about 0.5 ms |
| ... drawing of 5,000 lines and 300 circles | about 2.4 ms |
| ... 8 curves of 5,000 points | about 1.4 ms |
| Replace 5,000 lines | 16 ms |
| Waiting without input (`wait_for_input`), woken twice a second | 6 pictures in 3 s, processor time too small to measure |
| 3 threads making 3,000 changes each at the same time | no error |
| Memory with all of the above | 398 MB |
| Mouse and keyboard sent by a script to the invisible window | button, slider, text field and "slider released" all reported |
| Screenshot by the program itself | works, also on the invisible desktop |

The times per picture are uncertain by about 0.25 ms. For comparison: 60 pictures a second leave 16.7 ms each.

What changing a drawing of 5,000 lines costs [M, 2026-12-27]:

| Step | Time |
|---|---|
| Delete all lines | 2 ms |
| Draw them again | 17 to 19 ms |
| Change one end of each (`configure_item`) | 7 ms |
| Move or enlarge them together (`apply_transform` on their node) | 0.02 ms |
| Hide their node | below 0.01 ms |
| New pixels for an image of 512 x 512, as raw texture | 0.04 ms |
| ... as dynamic texture, from a list | 23 ms |

### The finished window

"Voice specialists" with real trainings, 1240 x 760 [M, 2026-12-26]:

| Question | Result |
|---|---|
| Open a page | 13 to 105 ms |
| Mouse over the network with 397 connections | 18 ms, at most 53 ms |
| At rest, invisible desktop | 3 % of one core |
| At rest, real desktop, beside a training with 3 runners | 4.9 % of one core, 177 MB |

### Which graphics card draws

Hardware acceleration is required (user, 2026-12-26). Dear PyGui has no drawing by the processor of its own: it always asks for a DirectX 11 device [C]. Read from the drivers that the program had loaded, on the computer with an NVIDIA RTX 4070 Ti and the AMD graphics in the processor [M]:

| Setting (`configure_app`) | Drawn by |
|---|---|
| nothing set, or `auto_device=True` | NVIDIA |
| `device=0` | NVIDIA |
| `device=1` | AMD |
| `device=3` | No card: the emulation of Windows, on the processor |

The numbers depend on the computer, so a card must be chosen by its name. The emulated one must be ruled out. `d3d10warp.dll` is loaded in every case and proves nothing.

## 4. Focus: our strictest rule

Our windows must never take the focus, the mouse or the front.

- The window activates itself when it is shown, also when the program is started with "show without activating" [M]. Dear PyGui has no option for it [C].
- **Solution, tested:** a Windows hook (`WH_CBT`, refusing `HCBT_ACTIVATE`) for our own thread while the window is being shown. The window appeared and did not become active; 4 attempts were refused. After the hook is released it can be activated as usual [M]. This is an official Windows function and simpler than the change of tkinter's call list that `QuietWindow` needs today.
- Showing the window with `ShowWindow` still lifts it to the front, even with "show without activating". `SetWindowPos` with `SWP_SHOWWINDOW | SWP_NOACTIVATE` and the place "bottom" does not [M].
- `set_viewport_pos`, `set_viewport_width` and `set_viewport_height` also bring the window to the front [C]. They may only be called before it is shown, or under the hook.
- On the real desktop, beside a running training: the window in use did not change in 12 seconds of watching [M].

## 5. What fits our viewer

| We need | Dear PyGui | Judgement |
|---|---|---|
| Networks with thousands of connections | `drawlist`, layers, transformations | Good. Today a picture is painted with PIL and exchanged |
| Lists with thousands of lines | `table` with `clipper` | Good. Only visible lines are drawn |
| Charts with zoom | `plot` (ImPlot) | Good, and new for us: zoom, cursor values |
| Curve with points to drag | `add_drag_point` in a plot, handlers for clicks | Works, but not used: the curve is drawn by our page as before |
| Linked sliders with locks | `slider_float` plus our `Split_Move` | The rule fits. Its slider looks too thick, so ours is drawn (`PageSlider`) |
| Colour change under the mouse | Its own controls have it, drawn parts do not [M] | Our `PageMouse` finds the part under the mouse |
| Hand as mouse pointer | Not available: it always answers with an arrow [M] | Our `PagePointer` answers Windows instead |
| "Counts when the field is left" | handler `item_deactivated_after_edit` | Exactly what we need, also reports a released slider |
| Tabs, no scrolling | `tab_bar`; `get_y_scroll_max` tells whether something does not fit | Good, easy to test |
| Undo keys | key handlers | Good. `ChangeHistory` stays |
| Graph of the audio pipeline (main application) | node editor (ImNodes) with links and a small map | Promising. How far cards can be styled must be tested later |
| Several operating system windows | not available, request #2420 is open [S5] | Use windows inside the window |

## 6. Known weak spots

| Weak spot | Effect | What we do |
|---|---|---|
| Scaled screens (#1081, #1380, #1777 open) [S5] | Blurry text and wrong sizes at 125 to 200 % | Solved: we declare the program "DPI aware" and make the contents again for the new scale. 100 to 150 % and back gives exactly the same sizes [M], with a scale set by the test. A second real screen with another scale was not tried |
| It draws all the time [S6] | Processor and graphics card work although nothing changes | `wait_for_input` plus a wake-up when there is news. Behind other windows it already rests 20 ms per picture [C] |
| Uses the graphics card | Shares it with trainings and games | Cap the pictures per second. Another graphics adapter can be chosen (`device`) [C] |
| File dialog of its own (#1351, #2057, #1903 report crashes with folders without access or with letters like æ) [S5] | Crash in ordinary folders | Never use it. Open the Windows dialog instead |
| Empty lists as chart data can crash later (#2557), numpy arrays in scatter charts (#2577) [S5] | Crash without a Python error | One place of ours hands over data: never empty, always lists |
| Mistakes in C++ end the program without a message | Hard to find | A log line before every larger change; trainings stay in their own processes, so they survive |
| Its controls look coarse beside ours: thick sliders, left-aligned numbers, one font size (user, 2026-12-26) | The first trial was refused for its look | Everything but text fields is drawn by classes of our own in `tools/page_ui/` [M] |
| Deleting a font that the last picture used [M] | The program crashes in the next picture | Fonts stay loaded, one set for each scale |
| Text in fractional sizes [M] | Blurry letters, although 2.3 promises sharp fonts in every size [S3] | Whole sizes only |
| A sign that the font lacks [M] | "�" is shown; no other font steps in | `PageFonts` draws such signs with Segoe UI Symbol |
| `add_drawlist` ignores `pos` [M] | Drawings appear one below the other | One child window for each drawing area |
| Layout: only tables can share the rest in a ratio [M] | Forms need work | Tables as grids; for the pages `PageGrid`, which follows the rules of tkinter |
| No system tray (#316) [S5] | Main application may want it | Decide when that is planned, with a small helper of its own |
| No screen reader support found | Blind people cannot use the application | Relevant before a public release of the main application. Nothing in Dear PyGui to build on |
| No tool for tests of its own | We must bring one | Messages to the window on an invisible desktop work [M] |
| `destroy_context` leaves the window open; the next message for it calls into memory that is free by then [M, C] | The program crashes if it goes on afterwards | `QuietStart.s_Close` detaches the window and closes it |
| tkinter and Dear PyGui in one thread [M] | Crash | Never both at the same time in one program |
| A hidden or covered window draws at most about 40 pictures a second, because it rests 20 ms [M] | Speed measured there looks too low | Judge by processor time per picture |
| While the window is moved or resized the drawing call does not return [S3] | Our own loop waits | Read data in another thread |

Measured with a trial application (5,000 connections): preparing the picture 475 ms in the reading thread, first drawing 164 ms, then 5.4 ms of processor time per picture. It was replaced by the whole window: `docs/plans/dpg_viewer_translation_plan.md`.

### How it behaves when something is wrong

All measured on 2026-12-27. The silent ones are the dangerous ones.

| Case | What happens |
|---|---|
| `get_value` or `delete_item` with an unknown tag | Nothing, no error |
| `set_value` of a slider with a text | An error, and the slider is set to 0 |
| Chart data with lists of different lengths | No error |
| `set_value` for a field while somebody types in it | Lost: the field writes its own text back |
| An exception in a callback | Printed only; the window goes on |
| Callbacks without `manual_callback_management` | Run in another thread than the loop |
| `functools.partial` as callback without that setting | Fails, because it has no `__code__` |
| `split_frame` in the thread that draws | Hangs forever |
| Asking for the size of an item before the first picture | `[0, 0]` |
| A tag used twice, no parent, an unknown option | `SystemError`; the reason is in the exception before it |

## 7. Rules for our code

1. One thread owns the window. A second one reads files and hands over finished results. (The pages of "Voice specialists" still read in the thread of the window, as they always did. New windows must not.)
2. `DesktopLoop` instead of `start_dearpygui`: it rests, calls the callbacks in its own thread and catches their errors.
3. No callback does work. It tells a class of ours what was wanted, so the same call can be tested without a window.
4. Every tag comes from one place. Two widgets with the same tag are an error.
5. Colours and fonts only through one theme class. A font stays loaded until the program ends.
6. The version is fixed in the requirements (2.3.1). A new one is taken only after the tests of the window have passed.

## 8. What the copy of "Voice specialists" taught us

**The way matters more than the library.** Two trials were written new with the controls of Dear PyGui. Both were refused: "does not match the old one, the gui looks bad", then "not a 1-to-1 copy ... hover over elements doesn't work" (user, 2026-12-26). The third way was accepted: the pages stay as they are, and a layer below them (`tools/page_ui/`, 31 classes) offers what they use of customtkinter, tkinter and PIL.

- For an application that exists, replace what draws, not the pages. Rules, texts and tests are kept, and 11 test files of the old window check the new one.
- For a new application, use Dear PyGui directly, with a design first.
- Compare pictures of both windows, page by page, before anybody is asked for a judgement. Look at hover, pressed and switched off too: a picture at rest does not show that they are missing.

**What a copy needs to agree to one pixel** [M]

| Finding | Effect when missed |
|---|---|
| tkinter's text width is that of PIL's `getlength` at the whole pixel size | Texts up to 6 pixels off |
| Segoe UI at 11 pixels is an exception: Windows draws it like size 12, with widths of its own | Long grey texts differ; about 1 % is left |
| tkinter breaks a line unless the space after the word fits too | Other line breaks |
| Dear PyGui counts the height of a line, tkinter that of a letter: factor 1.33 | Letters too small |
| Texts drawn word by word get uneven spaces | Draw whole lines |
| Letters are smoothed in grey, by Windows in colour | A small difference that stays |

**Drawings of PIL can be taken over.** `DrawnPicture` keeps the steps (line, circle, text) that a page paints, and `PicturePlayer` repeats them on the graphics card. No page had to change.

## 9. The later Rust application

`RUST_MIGRATION_GUIDE.md` names egui as the first choice. egui and Dear ImGui follow the same idea: the window is drawn from the present state every time. Classes that hold a state and a function that draws it can be carried over; today's tkinter widgets could not. This speaks for rule 3.

## 10. Not examined

- Whether the window slows a training down, and its cost on the graphics card while it is used.
- 8 hours and more without closing it.
- A real second screen with another scale.
- The node editor for the main application.
- Packing into an installer, Linux and macOS.

## Sources (read 2026-12-26)

- **S1** README of Dear PyGui 2.3.1, https://github.com/hoffstadt/DearPyGui (MIT)
- **S2** https://pypi.org/project/dearpygui/
- **S3** Releases 2.0.0 to 2.3.1, https://github.com/hoffstadt/DearPyGui/releases
- **S4** Contributors and changes, https://github.com/hoffstadt/DearPyGui/commits/master
- **S5** Issues, https://github.com/hoffstadt/DearPyGui/issues (numbers as given)
- **S6** Render loop, https://dearpygui.readthedocs.io/en/latest/documentation/render-loop.html
- **C** `src/mvViewport_win32.cpp` and `src/mvGraphics_win32.cpp` at tag v2.3.1
