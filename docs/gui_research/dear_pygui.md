# Dossier: Dear PyGui for the desktop applications

Status: research, 2026-12-26. Version examined: 2.3.1 (2026-05-01). Dear PyGui is the chosen framework for all Python desktop applications of this project (user, 2026-12-26). This dossier says what it can do for us, what it cannot, and what must be proven first.

Marks: **[S]** from a source below, **[M]** measured here, **[C]** read in its source code, **[J]** our judgement.

## 1. Verdict

It fits. Drawing large networks, long tables and charts is what it is good at, and that is what our viewer does most. Nothing found rules it out. Three things need work of our own: the start without taking the focus (solved, section 4), sharp display on scaled screens, and the looks of rows and forms, which it does not lay out by itself. Two things it does not have: screen reader support, and more than one window of the operating system per program.

## 2. What it is

- Python functions around Dear ImGui (C++), with ImPlot for charts and ImNodes for node graphs. The graphics card draws, on Windows through DirectX 11 [S1].
- The program describes widgets once and they stay, as in other frameworks. Dear ImGui underneath draws everything anew for every picture [S1].
- MIT licence, no further Python packages needed, 5.4 MB installed [S2, M].
- Ready builds for Python 3.8 to 3.14 on Windows, Linux and macOS (Apple processors only since 2.2) [S2, S3]. There is none for 3.15 yet; the change is made in the repository but not released. Our tests on 3.15 are optional, so this blocks nothing.
- State of the project: 15,700 stars, 302 open issues, last change 2026-12-19. Releases 2.2, 2.3 and 2.3.1 came in 2026 and fixed old thread and crash problems [S3, S4]. Almost all work since May is by one person [S4]. That is the largest long-term risk.

## 3. What was measured

Windows 11, Python 3.12, on an invisible desktop. The program therefore drew nothing on a screen: the times are the processor's part only. The cost on the graphics card, and the feel at 60 pictures a second, are still open.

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
- Still open: the same test on the real desktop, with another program in use.

## 5. What fits our viewer

| We need | Dear PyGui | Judgement |
|---|---|---|
| Networks with thousands of connections | `drawlist`, layers, transformations | Good. Today a picture is painted with PIL and exchanged |
| Lists with thousands of lines | `table` with `clipper` | Good. Only visible lines are drawn |
| Charts with zoom | `plot` (ImPlot) | Good, and new for us: zoom, cursor values |
| Curve with points to drag | `add_drag_point` in a plot, handlers for clicks | Good. The rules stay in our `GoalCurve` |
| Linked sliders with locks | `slider_float` plus our `Split_Move` | Good |
| "Counts when the field is left" | handler `item_deactivated_after_edit` | Exactly what we need, also reports a released slider |
| Tabs, no scrolling | `tab_bar`; `get_y_scroll_max` tells whether something does not fit | Good, easy to test |
| Undo keys | key handlers | Good. `ChangeHistory` stays |
| Graph of the audio pipeline (main application) | node editor (ImNodes) with links and a small map | Promising. How far cards can be styled must be tested later |
| Several operating system windows | not available, request #2420 is open [S5] | Use windows inside the window |

## 6. Known weak spots

| Weak spot | Effect | What we do |
|---|---|---|
| Scaled screens (#1081, #1380, #1777 open) [S5] | Blurry text and wrong sizes at 125 to 200 % | Declare the program "DPI aware" ourselves (works [M]), choose the font size by the scale of the screen. Since 2.3 fonts are drawn sharply in every size [S3]. Must be checked when the window moves between screens |
| It draws all the time [S6] | Processor and graphics card work although nothing changes | `wait_for_input` plus a wake-up when there is news. Behind other windows it already rests 20 ms per picture [C] |
| Uses the graphics card | Shares it with trainings and games | Cap the pictures per second. Another graphics adapter can be chosen (`device`) [C] |
| File dialog of its own (#1351, #2057, #1903 report crashes with folders without access or with letters like æ) [S5] | Crash in ordinary folders | Never use it. Open the Windows dialog instead |
| Empty lists as chart data can crash later (#2557), numpy arrays in scatter charts (#2577) [S5] | Crash without a Python error | One place of ours hands over data: never empty, always lists |
| Mistakes in C++ end the program without a message | Hard to find | A log line before every larger change; trainings stay in their own processes, so they survive |
| Its controls look coarse beside ours: thick sliders, left-aligned numbers, one font size (user, 2026-12-26) | The first trial was refused for its look | Everything but text fields is drawn by classes of our own in `tools/page_ui/` [M] |
| Deleting a font that the last picture used [M] | The program crashes in the next picture | Fonts stay loaded, one set for each scale |
| Text in fractional sizes [M] | Blurry letters | Whole sizes only |
| `add_drawlist` ignores `pos` [M] | Drawings appear one below the other | One child window for each drawing area |
| Layout: no "fill the rest, in a ratio" | Forms need work | Tables as grids, one layout helper of ours |
| No system tray (#316) [S5] | Main application may want it | Decide when that is planned, with a small helper of its own |
| No screen reader support found | Blind people cannot use the application | Relevant before a public release of the main application. Nothing in Dear PyGui to build on |
| No tool for tests of its own | We must bring one | Messages to the window on an invisible desktop work [M] |
| `destroy_context` leaves the window open; the next message for it calls into memory that is free by then [M, C] | The program crashes if it goes on afterwards | `QuietStart.s_Close` detaches the window and closes it |
| tkinter and Dear PyGui in one thread [M] | Crash | Never both at the same time in one program |
| A hidden or covered window draws at most about 40 pictures a second, because it rests 20 ms [M] | Speed measured there looks too low | Judge by processor time per picture |
| While the window is moved or resized the drawing call does not return [S3] | Our own loop waits | Read data in another thread |

Measured with a trial application (5,000 connections): preparing the picture 475 ms in the reading thread, first drawing 164 ms, then 5.4 ms of processor time per picture. It was replaced by the whole window: `docs/plans/dpg_viewer_translation_plan.md`.

## 7. Rules for our code

1. One thread owns the window. A second one reads files and hands over finished results; reading must never happen while a picture is drawn. (A refresh of today's window takes 18 ms, more than one picture at 60 per second.)
2. Our loop instead of `start_dearpygui`, so that we decide when to rest.
3. No callback does work. It tells a class of ours what was wanted, so the same call can be tested without a window.
4. Every tag comes from one place. Two widgets with the same tag are an error.
5. Colours and fonts only through one theme class.
6. The version is fixed in the requirements (2.3.1). A new one is taken only after the tests of the window have passed.

## 8. The later Rust application

`RUST_MIGRATION_GUIDE.md` names egui as the first choice. egui and Dear ImGui follow the same idea: the window is drawn from the present state every time. Classes that hold a state and a function that draws it can be carried over; today's tkinter widgets could not. This speaks for rule 3.

## 9. Not examined

Cost on the graphics card, scaled screens, the start on the real desktop, packing into an installer, Linux and macOS, weeks of continuous running. Results for the window: `docs/plans/dpg_viewer_translation_plan.md`, section 4.

## Sources (read 2026-12-26)

- **S1** README of Dear PyGui 2.3.1, https://github.com/hoffstadt/DearPyGui (MIT)
- **S2** https://pypi.org/project/dearpygui/
- **S3** Releases 2.0.0 to 2.3.1, https://github.com/hoffstadt/DearPyGui/releases
- **S4** Contributors and changes, https://github.com/hoffstadt/DearPyGui/commits/master
- **S5** Issues, https://github.com/hoffstadt/DearPyGui/issues (numbers as given)
- **S6** Render loop, https://dearpygui.readthedocs.io/en/latest/documentation/render-loop.html
- **C** `src/mvViewport_win32.cpp` and `src/mvGraphics_win32.cpp` at tag v2.3.1
