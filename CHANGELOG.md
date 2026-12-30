# Changelog

All notable changes to Simply Voice *(Python POC, called ResonantAudio until 2026-12)* are documented here.
The newest entries come first: the unreleased work, then each release with its detail log, and at the end the
Phase 3 baseline of 2026-12-04, which covers everything before it.

---

# Unreleased

## The page says what is wrong and what to do (2026-12-30)

- A click on **The app does not answer** in the status bar opens what to do.
- When AI Denoise removes no noise, because the PC is too slow, a model is missing or something failed, the first tab of
  its dialog says so too. Before, only the **Live** tab did.
- After the question at the first start, the window says to choose a virtual input under **Virtual Output**, so that
  others hear you with the filters. While a virtual input is in use, it shows the delay for OBS as before.
- When your microphone only delivers telephone quality, that question names the microphone and says that you can choose
  another one in Settings.
- When a speech detector that you choose does not load, the message says why, and that the present one goes on.
- With **Echo Cancelling** switched off in its dialog, the live card and **Stats** say that it is off. They used to say
  that no sound comes from your speakers.
- **What the app reports** marks a filter that has a problem only in what you hear yourself with **(monitor)**. It used
  to say **(audition)**.
- When the virtual input stops by itself, a message says that others do not hear you and what to do, and another one says
  when it runs again. Until then the status bar says **Notice** instead of **All OK**.
- A screen reader now says when the app stops answering and when it answers again. It also says when the status changes,
  for example to **Filter problem** or **No Sound**.
- A screen reader now says when a model is installed or its download failed. The keyboard focus is no longer lost then.
- On a filter card, a screen reader now says which key opens the menu: the menu key or Shift+F10.

## Smaller fixes to sound and page (2026-12-30)

- After a long whistling tone while your speakers play, the echo canceller no longer cuts your voice at the pitch of
  that tone.
- After an error inside AI Denoise your voice stays in time. Before, it could come too early from then on, or AI Denoise
  stopped removing noise.
- After a switch of the Noise Gate from Peak to RMS, or to Basic, it listens to the sound of now. Before, an
  old loud sound could open it for a moment.
- When AI Denoise moves from the graphics card of your game to another device, the app gives back its priority on that
  card, so your game goes first there again.
- The slider **Residual Echo Suppression** of the echo canceller moves in steps of 0.5 dB, so it can be put on its
  default of 16.5 dB again.
- In the Advanced dialogs of the Noise Gate and the Speech Gate, the sliders for opening and closing have the same scale,
  so you see which one is lower. Close stops at the highest value that Open allows.
- In **Compare**, a jump to the end of a playing take stops there. Before, the take started again from the beginning.
- Escape in the **Add filter** menu puts the keyboard focus back on the **+** button.
- The app also closes when a write to its log file hangs, for example on a disk that does not answer.
- In the documentation pages, a screen reader can jump from heading to heading, and it says who sends each message of a
  sequence diagram to whom.

## The volume sliders do what they say (2026-12-29)

- The lower half of **Target Output Volume** in the compressor now makes your voice quieter, and so does the button
  **Soft (-6 dB)**. Before, everything below about -2 dB sounded the same. If you saved such a value, your voice is
  quieter now; set the slider to about -2 dB to get the old sound. The ready-made setups sound as before.
- A large change of the microphone gain or of the output gain while you talk no longer clicks. The change also goes on
  smoothly when the smoothing time is changed during it.
- **Close Threshold** of the Noise Gate can no longer be set above the open threshold. There it had no effect.
- Changing the timing of the limiter while you talk no longer ticks in a deep voice.

## Changes made in another tab (2026-12-29)

- When the app is open in two tabs, each takes over the settings that were changed in the other one. Before, the older
  tab could overwrite them. An open filter dialog says that its values were changed in another window.

## One list of ready-made setups (2026-12-29)

- **Settings → Set Up Everything at Once** and the question at the first start now offer the same eight setups. New are
  **Microphone further away, quiet room** and **Microphone further away, noisy place**; they have the values of the two
  presets of that kind. The list also has **Custom**, your own settings.
- The other presets of the Settings page (for a close microphone, and Broadcast Pro) are gone, and so is the button
  **Set up for what I do…**. If you used one of the old presets, everything sounds as before and the list shows
  **Custom**.
- As soon as you change a filter after choosing a setup, the list shows **Custom**.
- A setup chosen on the Settings page puts its filters into Basic, like the answer at the first start.
- Settings files have version 12 (settings schema 12). Older files and exports still load; the old preset is left out,
  and an import says so. A copy of the old file is kept as `settings.v11.json`.

## Devices that cannot be read are not called missing (2026-12-29)

- When Windows does not let the app read the sound devices, the page says **The sound devices could not be read**. It
  used to say that there are none, or that every device is already listed.
- A chosen output then stays chosen, and the app tries again by itself until it can open it.

## Room echo removal follows the room time that is set (2026-12-29)

- **Room RT60 Decay** of Echo Cancelling now means what it says: the estimated room echo falls by 60 dB in the time that
  is set. It used to take twice as long, so 450 ms acted like 900 ms.
- At the default of 450 ms the difference is small: with test voices in rooms of 300 and 450 ms the echo in pauses is
  lowered as before (within 0.1 dB), in a room of 700 ms by 0.5 dB less. For a long echo set the time of your room.

## Plain words on the main view (2026-12-29)

- The status bar says **The app does not answer** instead of **Offline**, with a hint what to do, and **Connecting…**
  while the page starts.
- The health text in the status bar reads **All OK**, **Errors: 2** or **Filter problem**. A card with a problem says
  **PROBLEM** or **SWITCHED OFF** instead of **FAULT** or **AUTO-BYPASS**.
- The cards of the two gates read **ON**, **OFF** and **DETECT ONLY**, like their dialogs. Every other card that is
  switched off now says **OFF** too, instead of its last setting.
- A warning from the start, for example about a missing microphone, no longer disappears with the next message. The
  status bar shows **Notice**, and resting the mouse on it shows the warning until it is no longer true.
- A click on the health text in the status bar, or Enter on it, opens **What the app reports** with all warnings and
  errors.
- A screen reader now says the short messages at the top of the window.
- A message about a locked filter names the filter by its title, not by its internal name.
- One thing has one name: the page and its messages say **filter** (no longer also node or chain), **setup** for the
  ready-made setups (no longer also profile or preset), and **Not available yet** for the filters that are still planned.
- Messages about the monitor say **You now hear yourself through…** and **You no longer hear yourself**. The sound
  without any filter is called **Microphone without filters** (was **Raw Bypass**).
- The filter dialogs and their help boxes use plain words and say first what you hear. Some new names are **Scream
  Guard**, **Even Out My Volume**, **Rumble and Pop Filter** and **How Fast the Volume Comes Back**. The box for the
  graphics card in AI Denoise is called **Noise removal goes before my game**.
- Every setting of Echo Cancelling has the same name in its dialog and in its help. **Dereverb Strength**, **Manual Delay
  Offset** and the Noise Gate's **Level Detector Mode** have a help text of their own.
- While a model is downloaded, its card says **Downloading…** with the size.
- The list of microphones shows the names alone. The sound system stands before a name only when that name is listed more
  than once.
- When the room cannot be measured for the Noise Gate because no sound runs, the message says what to do.
- When a filter refuses a value or a wire, the message says why in plain words.
- Compare calls the two levels of a track **Loudest Moment** and **Average Loudness** everywhere, and its first steps say
  how to choose the filters that are recorded.
- Small texts are larger, for example the names on the cards in a small window.

## Your PC and the delay of each filter, first version (2026-12-29)

- **Settings → Your PC** shows the processor, the graphics card, the memory and a rough class of your computer
  (Budget, Mid-range or High-end PC). The class changes nothing by itself. With little memory a line says so.
- **AI Denoise** says in one line when the model is close to the limit of your PC or too slow for it, and names a
  lighter one.
- Every filter dialog shows its **Estimated filter delay**, in Advanced also its parts. A click on **Total delay** in the
  status bar lists all filters, the longest first. While no sound runs the numbers are estimates ("about").
- The class of the computer is no longer a saved setting (settings schema 11). Older settings files and exports still
  load; the old value is left out.
- The buttons for simulated PCs are gone from the test bar.

## Test recordings with a clear licence (2026-12-29)

- The six voice clips in `tests/samples` are new. Their speech is published under CC BY 4.0 (University of Edinburgh) and
  the noise in them is calculated. The licence of the old clips was unknown; they are still in the Git history.

## The speech gate stays open while you talk (2026-12-29)

- After a short dip in your voice the speech gate could close in the middle of speech. Now an open gate closes only
  while the detector finds too little speech to keep it open.

## The Noise Gate's Peak detector works (2026-12-29)

- With **Peak** the Noise Gate no longer flickers or chops words: its level now falls slowly after each peak of the
  voice instead of dropping at every zero crossing. **Hold** and the close threshold had no effect with Peak; now they
  work as with RMS.

## The Noise Gate starts right while you talk (2026-12-29)

- When the sound starts in the middle of a word, the Noise Gate no longer takes your voice for the noise of the room, so
  it cuts off less of the first second. The Noise Gate's golden reference was recorded anew for this.

## Clicks on calls (2026-12-29)

- Switching the speech gate on while you talk no longer clicks: your voice fades in. The short silence before it, as
  long as the look-ahead, stays.
- A speech gate that fails no longer clicks. With **Mute** chosen under **If detection fails** your voice fades out within
  10 ms, otherwise it fades in.
- With **Mute** chosen there, listening to the speech gate and AI Denoise together no longer starts with a hole of about
  0.4 s.
- The first **Solo** of a filter with a delay (echo canceller, limiter, AI Denoise, speech gate) no longer starts with a short silence
  and a jump to full sound: the microphone plays until the filter has sound, then fades over. Your sent voice is
  not affected.
- The app now runs at high priority (Task Manager shows "High"), so a game that fills the processor no longer stops its
  sound for a moment while the web page is open. On Linux and macOS this needs a right that most accounts do not have;
  the app then runs as before.
- A moment in which the computer is too busy to fetch the microphone's sound (up to about 50 ms) no longer cuts a piece
  out of your voice. With small buffers this happened after 10 ms already. The delay stays the same (`KD-072`).
- **Lost at microphone** also counts sound that Windows dropped because the app came too late. Until now this
  loss was not shown. When the app itself has to leave sound out, the voice goes on without a click (`KD-072`).
- Windows 11 can no longer slow the app's timers while its window is hidden, for example behind a full-screen game.
- **Dropouts** also counts the short holes that Windows plays when the app hands over sound too late. Until now the
  number stayed at 0 while a listener heard clicks (`KD-071`).
- When the sound for the virtual input runs out, it fades out over 5 ms and fades in again when it returns, and a skip of
  queued sound after a stall is a 5 ms blend. Both were hard cuts, heard as clicks (`KD-070`, `KD-074`).
- The app keeps 40 ms of sound ready for the virtual input instead of 20 ms, so a block that is 30 ms late is no longer
  heard. Your voice arrives up to 20 ms later, less at buffer `1024` and not at all from `2048` on; **Total delay**
  shows it. The headphone monitor of the app has the same reserve (`KD-070`).
- On Windows the buffer of the output device is 50 ms instead of 20 ms, so the app may hand over its sound up to 45 ms
  late without a hole. Your voice and the headphone monitor arrive about 30 ms later; **Total delay** shows it for your
  voice (`KD-071`).
- While your headset plays sound, the echo canceller no longer puts fine clicks and crackle on your voice: it blends
  each change of its echo estimate. Measured on sample recordings; listening on a call is still open (`KD-069`). The
  echo canceller's reference audio of the golden tests was recorded anew for this.
- A late AI Denoise block plays your microphone as quiet as the sound before it instead of at full level, so no puff of
  room noise comes between words. A word that starts in such a block can begin up to 21 ms later (`KD-073`).
- **Extra stability buffer** of AI Denoise is 20 ms by default instead of 0, so your voice arrives 20 ms later. New
  setups, a reset to the defaults and settings files from before the buffer existed get it; a saved value stays, so
  raise a saved 0 ms by hand (`KD-073`).
- The speed check at start counts all the work that can fall into one block. At large buffer sizes without a stability
  buffer, a model that is too slow for that now gives way to the next one (`KD-073`).
- When a noise removal model is ready while you talk, your voice goes on and is blended into the cleaned one.
- A failed block in a part of the chain is covered without a click and without changing the delay (`KD-077`).

## Changing where you hear yourself (2026-12-29)

- Changing where you hear yourself, or switching the monitor, no longer restarts the sound. The voice you send goes on
  without a gap, and a running recording goes on too. Before, the microphone closed and opened again.

## Wires, ready-made setups and settings files (2026-12-29)

- A wire can be clicked again: point at it to see it in red with a hint, click it to remove it. Until now only the
  input pin and the right-click menu removed a wire.
- Changing the wires while you talk no longer clicks: the sound fades from the old chain to the new one in 5 ms.
- The **Add filter** menu puts a new card into the path that your voice takes. Before, it could end up beside it when a wire had
  been drawn past a card.
- A setup, an import or a reset during a call touches only the filters whose settings change. The others go on,
  so the echo canceller keeps what it has learned about your room.
- A setup keeps the speech detector you chose and what happens when it fails.
- The microphone and output levels in older export files are taken over. Before, the import refused them.
- A limiter speed that a settings file names brings its own times with it.
- An import that changes one filter leaves the values of the other filters alone. Before, a value that differs from the
  chosen preset could go back to that of the preset.
- An equalizer preset of your own that an imported file names but does not hold is shown as **Custom**, and the import
  report says so.
- Exported files no longer hold the names of your microphone, speakers and outputs. In older files they are skipped, and
  the import report says so.
- Saved values or wires that the app cannot use at the start are still replaced, but the settings file is copied first
  and the message names the copy.
- Quick changes made just before an import, a reset or a setup no longer overwrite a part of it.
- A preset, a reset or a setup that the app could use only in part says what was left out.
- `PUT /api/settings` with only some sections keeps the others. Before, it put filters, wires and card places back to the
  defaults. A document without `schema_version` is read as one of today.

## Devices, echo cancelling and AI Denoise (2026-12-29)

- When DPDFNet-2 is chosen but not downloaded, AI Denoise takes another model and says so. Before, it stayed off from the
  next start on.
- After a model failed to load, a reset or an import that changes the model or the processor lets AI Denoise try again.
  Before, it stayed at fault until the app was restarted.
- A noise removal model that starts again while you talk no longer leaves a short hole in your voice.
- The echo canceller keeps the sound of your speakers through a stall of the computer of about 100 ms.
- When the app cannot hear your speakers, the live card of the echo canceller says why. It used to say that your
  speakers are quiet.
- The echo canceller no longer listens to a virtual cable that is the default speaker of Windows: it carries your own
  voice, which would then be removed.
- Changing between **Basic** and **Advanced** also starts or stops listening to the speakers when the echo canceller
  needs it.
- While your microphone is unplugged, a setup, an import or a preset no longer switches to another microphone.
- A recording of **Microphone without filters** stands at the same moment as the raw track.
- Without WASAPI (Linux) a microphone that is listed twice can be chosen in both places.

## Smaller fixes on the page (2026-12-29)

- A choice in a filter dialog keeps the keyboard focus. **Lock gain** of the equalizer also locks the faders and number
  boxes.
- Messages appear over the title bar and no longer cover buttons and sliders.
- A double click on a button that asks first no longer confirms it at once.
- The keys of Compare also work after the volume slider was used, and Space presses a button chosen with Tab.
- Filters that are switched off show no old readings. With a silent microphone the live card says **No sound arrives.**
- With a lost microphone the monitor says that you will hear it once the microphone is back.
- The slider **Double-Talk Sensitivity** of the echo canceller can be put on its default again.
- The curves of the equalizer and the high-pass filter are sharp at 125 and 150 % Windows scaling.

## Recordings on a slow disk (2026-12-29)

- When the disk stalls as a recording ends, the recording is no longer saved empty or cut short. The page says that the
  disk does not answer, and offers the recording once it is saved. Until then no new recording starts: before, two
  recordings could write into the same files.
- A disk that stalls while the description of a recording is written no longer holds the stop. A recording whose
  description cannot be saved is listed in Compare all the same, and says so.
- An error in the app that damages a block of a recording no longer shifts its two tracks, and the recording says how
  much sound is concerned.

## A lost or late microphone (2026-12-29)

- When no microphone is there at the start, the sound starts by itself once one is plugged in.
- While the app waits for a lost microphone, the monitor, a recording or a new buffer size no longer open whatever
  device has its old number. Changes are kept and used once the microphone is back; a recording is refused with
  "Waiting for the microphone to come back". Choosing another microphone still works at once.

## Starting the app a second time (2026-12-29)

- A second app on the same port ends at once and says that the port is in use, before it opens the microphone or
  touches a file. On Windows both ran side by side until now and wrote the same settings.
- With Docker only your own computer reaches the app. Until now a program on any device in the network could
  control it and listen.
- `stop` and `restart` of the run scripts end only this folder's app. Before, they could end another program that had its
  old process number or had `main.py` open.
- In turn they can miss an app started through a wrapper, such as `python -m debugpy main.py`: `run.sh` no longer finds
  it, and on Windows it is found only when this folder's `.venv` runs it as `main.py` without a path. End such an app
  where you started it.

## The ResonantVAD detector is removed (2026-12-29)

- The own speech detector, which never got a trained model, is gone with its training tools (`tools/vad_training/`),
  their requirements, tests and plan. Silero stays the detector, the built-in heuristic one its stand-in; both detect
  exactly as before.
- Saved settings and exported files that name ResonantVAD load with Silero, and the app says so once.
- No training data is stored outside of users' and maintainers' computers (`LICENSING.md`).

## Speech gate settings (2026-12-29)

- The setting **Singing Opens Gate** is gone: no speech detector of the app could tell singing from speech, so it never
  changed anything. Older settings files and exports that hold it load as before.
- A detector file that cannot be loaded no longer replaces a running Silero with the simple detector. The message says
  that the present detector goes on, and why.

## Documentation deck (2026-12-29)

- Page 5 opens with the whole application as one graph: every module with its classes and all relations between them.
  Pan and zoom, close and open modules, point at a class to see what it uses and what uses it, click it for its
  flowcharts. "Whole application" leads back to the same place.
- The deck is easier to use without a mouse: the view follows the keyboard focus, and a screen reader says what is chosen
  and reads the sequence diagrams.
- `docker compose up docs-deck` builds the deck and its data in Docker and shows it on http://127.0.0.1:8770/.

## Echo canceller, resampler and internal rate (2026-12-29)

- The step size of the echo canceller is now the highest learning rate itself, `0.20` to `0.85`, so its whole slider
  works. Before, everything below `0.12` and above `0.52` changed nothing.
- Settings schema 10: saved step sizes are converted once, the sound stays the same (the default `0.45` is now `0.7425`).
- A new echo canceller starts at exactly the values its strength of 75 % stands for: step size `0.721875`, depth
  `16.5 dB`, double-talk sensitivity `0.675`. Switching a new one to Advanced shows these instead of `0.7425`, `18 dB` and
  `0.55`. Saved setups keep their sound. The echo canceller's reference audio of the golden tests was recorded anew for
  this.
- Sound above full scale is no longer clipped when the sample rate is converted, so AI Denoise sounds the same at every
  rate. The output still limits it.
- The app always calculates at 48 kHz. Another saved internal rate becomes 48 kHz; microphones and speakers keep their
  own rate and are converted.

## Setup paths and built pages (2026-12-29)

- **Setup asks how to go on when Python or Node.js is missing**: install them for you, list what to install, or use
  Docker. `--install`, `--manual` and `--docker` answer beforehand. Without a terminal it never asks.
- `setup.ps1 --install` uses winget in the open window, so you see and answer its licence questions. The new programs
  are found without a new terminal.
- `sudo ./setup.sh --install` knows apt, dnf, pacman, zypper and apk, and Homebrew without sudo. Only the package
  manager runs as root; everything in the folder stays yours. A version that does not fit is named, not installed.
- `./setup.sh --docker` on Linux: choose the main microphone, an ANC microphone (not used yet) and the virtual cable.
  The container uses the sound server of the desktop. On Windows and Mac it explains the limits.
- When a crash cut off the record that setup keeps, the next start runs setup again. On Windows every start ended with an
  error until now.
- **The built web interface and documentation deck are no longer in git.** Setup builds them, and every start builds the
  web interface again when its sources changed. Node.js 22.18 or later is needed for that. If a build fails, the app
  starts with the earlier one. In an existing folder run `run.ps1 restart` (`run.sh restart`) once after the update.
- The Docker image builds the web interface itself, and CI builds both pages instead of comparing them.
- `docs_extractor --verify` checks that the deck can be generated and that the roadmap and plan data are current.

## Full code review fixes (2026-12-28)

A review of the whole code base and the fixes it led to. These fixes left the reference audio of the golden tests
unchanged; later work above recorded the echo canceller's anew.

### Sound and devices

- The echo canceller lost most of the sound at buffer sizes of 2048 and above. It now keeps every sample.
- Switching speaker cancelling or dereverb fully on or off fades. After a resume the canceller forgets the old speaker
  sound and keeps the learned echo. Its delay search drops a lone guess after a long run without new peaks.
- A change of the compressor lookahead while it runs blends over 20 ms instead of jumping.
- **Solo** of a node is built away from the audio thread, and its background workers restart with the audio.
- The audio, speaker capture and speech detector threads run at audio priority. Objects made at start are frozen, so
  memory clean-up pauses stay out of the audio.
- The speaker capture reopens when it is lost or the default speaker changes. Outputs reopen when the buffer size
  changes, and blocks an output drops are counted. All loopback packets count when the two clocks are matched.
- Starting the engine now fails, and says so, when the microphone does not start. A microphone is opened by the name you
  picked, not by an old number. A failed microphone change whose way back also fails keeps retrying.
- **Refresh devices** that fails or runs twice at once no longer leaves the app without devices until a restart. It is
  refused while another audio stream is still open or just opening; the list then stays as it was.
- Choosing a microphone that is no longer there is refused and says so. It was saved while the old one stayed open.
- **Refresh devices** also brings back a lost microphone that is plugged in again, and keeps one you choose meanwhile.
- A recording whose second file cannot be created leaves no half-opened take. A capture that cannot start names the
  Windows call that failed.
- An infinite sample becomes silence instead of a full-scale one, and a NaN no longer stays in a filter or the loudness
  reading. The limiter also holds its ceiling for peaks above +48 dBFS.
- The compressor's RMS level stays current in Peak mode. A detector filter that is switched on starts without old sound.
  The deadline of an audio block follows the microphone's sample rate.
- A part that refuses a setting or a reset now counts as a fault. A refused setup raises an error instead of going on,
  for example a high-pass design, or a sample rate that is not a whole number from 8 to 192 kHz.
- The noise gate, high-pass filter and echo canceller report a setting or a setup their DSP refused as an error. Gate
  thresholds sent together apply the same way in any order.
- Room Dereverb at 0 % with residual echo suppression at 0 dB no longer adds 8 ms of delay. After a reset the gate and
  the echo canceller show idle readings at once.
- A speech detector on a low-rate microphone no longer overflows its sample buffer at large buffer sizes.
- A processing graph without an input or an output node is silent. A graph change that cannot be built is refused
  instead of half applied.
- Switching the DC blocker blends instead of clicking. Entering, changing and leaving **Solo** no longer clicks, and
  Solo does not wait while the wiring changes. Audio that starts again in Solo begins clean. A node whose Solo copy
  cannot be built is reported once, and you hear the master output meanwhile.
- The noise gate's auto floor follows a room that gets louder, for example a fan that starts, also with the Peak
  detector. A change of the gate lookahead blends instead of leaving a hole.
- The echo canceller that is switched on again removes the echo as soon as before, now without clicks from the
  reflections of the room.
- The echo canceller learns anew after a change of the manual delay, and learns again after **Basic** at zero strength.
- Resampling to a second clock keeps its filter history at large buffer sizes. One damaged sample no longer shuts the
  gate. Blocks that all fail to process no longer stop the engine as if the microphone was lost.
- **Measure room noise** (it was **Calibrate Room Floor**) says that you must stay silent, and then shows the new and the
  old levels. It is refused while the audio is stopped, the gate is off or not wired. It gives no levels and
  says why when the microphone is silent (muted) or the sound changes like speech.
- A speech detector that fails or gives no usable answer shows as a fault on the Speech Gate, not as silence. A model
  file that does not load is refused.
- A node that refuses a new value gets its old settings back. A second wire into one input, or a node that feeds the
  voice chain without getting sound, is refused with the reason. A node that cannot be built is named and the chain
  stays.
- Dropouts are counted in more places: failed output blocks and device callbacks are part of the number at
  **Stream Into Virtual Input**, and sound Windows loses before the app gets it is counted and logged. **Stats** shows
  the same number of dropouts, and what was lost at the microphone.
- The speaker is captured for echo cancelling only while the engine runs. A speaker whose sample rate cannot be
  converted is refused, and one entry that cannot be read no longer empties the device list.

### AI Denoise

- A slow model is timed up to three times at start before it is refused.
- No hole in your voice when the model's stream restarts, and blocks that arrive while it starts are kept. The model
  keeps its memory when AI Denoise is switched on again.
- Clearer errors: a start without a fresh stream or shared memory, a DPDFNet start state that cannot be built, a damaged
  Inworld install mark, a failed hardware detection. Inworld's process no longer waits on the wrong process at start.
- Apple model files are only asked for on a Mac with an Apple chip.
- An engine that cannot be switched in is reported. A restarted stream forgets a late answer, and the graphics card is
  looked up again before a model restarts.
- The panel lists only noise removal models.
- The game warning names only the hotkeys Windows granted and offers **Switch to a smaller model** only when the app
  can restart itself. A restart that fails because the app cannot start itself says so.
- A model that was asked for is used as soon as it has been downloaded, without a restart.
- After three failed starts in a row the node shows a fault instead of trying forever. A new sample rate is kept while
  the model is busy, and an Inworld process that stops answering is restarted.
- A model is never installed without its licence text, and Inworld only counts as installed with its pinned weights.

### Web page

- A locked node stays still under the pointer, the picked pin pulses and the equalizer's output slider has its side gap.
- **Active** in the add node menu shows red, because it removes the node.
- Controls that cannot be used all look faded in the same way, and all sliders follow one colour rule.
- The old processing device setting "any graphics card" also means a Mac's graphics.
- `npm run dev` forwards the app's requests to the running app.
- Messages say **the app**, not server or backend. Settings, presets, the add node menu and the page titles use plain
  words. Two buffer sizes are now called **Default** and **Troubleshooting**.
- Every setting in the node dialogs has a help mark. Wires and pins have tooltips.
- A card or live view without data shows dashes or **IDLE** instead of a guess or an old value, also for a bypassed
  compressor or limiter.
- Messages stay for a few named times: 2.8 s for a confirmation, 5.2 s for an error that needs reading.
- A saved device that is not connected shows in every device list. A refused setting says why.
- A node has one name everywhere, for example **Virtual Output**, **High-Pass Filter**, **Speech Gate (VAD)** and
  **Peak Limiter**, on its card, in the add node menu and in dialogs.
- Both gates say **OPEN** and **CLOSED**, on their cards and in their dialogs (the Noise Gate no longer says **GATED**).
  Cards and dialogs name the microphone gain, the denoise model and the equalizer preset alike.
- **Audition Target** is now **Monitored**, **Selected Filter** is **Monitored Sound**, and the switch of a node dialog
  reads **On** / **Off**. A preset list with no preset chosen reads **Custom**.
- Help texts use plain words and name their choices. Two settings were renamed: **Target Output Volume (What Others
  Hear)** and the gate's **Close Threshold**.
- The limiter's reaction shows the release time in use. The speech gate's look-ahead number follows its slider while
  you drag it. An unreadable EQ band count keeps the current one.
- The noise gate's **Basic** live view draws the stored close threshold. The speech model download shows the size the
  app reports.
- While the app does not answer, the status bar reads **Offline**, and values that are no longer live show dashes.
- A page opened before the app is ready connects by itself as soon as it can. Until it has read your settings it saves
  nothing, so its built-in defaults cannot replace them.
- Problems at the start (no microphone, a saved microphone that is missing, refused saved values) are shown once as a
  message. While the sound could not start, the status bar says **No Sound** instead of **DSP Healthy**.
- When a missing wire cuts your voice off from the output, the graph says so and offers **Reset Wires**.
- When the app does not take a change (wires, the **OK** of a node dialog, **Settings**, another microphone), the page
  goes back to what the app uses. Quick changes reach the app in the order you made them.
- **OK** on **Settings** changes the nodes between **Basic** and **Advanced** only when you changed the level of detail.
- A page gives a read 15 s and a change 30 s, then says **The app does not answer**.
- The **Monitor** and **Rec A/B** buttons show what really runs, also after a failed request, a double click or a
  change made in another tab. A choice of what to monitor that the app refuses is taken back.
- The default device stays chosen for the monitor after a reload.
- **Cancel** keeps the levels of a room calibration.
- The compressor curve shows what runs in **Basic**, the high-pass curve shows slope and resonance, and slider marks
  stand at their values. Help texts name the factory defaults.
- **Reset Defaults**, **Reset Wires** and the × of a recording ask before they act. In the add node menu a node on the
  canvas has a ✓, and only its **Remove** button takes it away.
- The keyboard opens cards, help and the right-click menu, moves in a recording and stays inside an open dialog.
  **Connect to…** in the right-click menu leads a wire without dragging.
- A press on a pin no longer opens the settings of its node, and a card cannot be dragged off the canvas.
- A node's preset reads **Custom** as soon as one of its values is changed, so the preset can be chosen again.
- In **Basic** the live cards say in one sentence what happens, for example **Your voice passes.** The measurements are in
  **Advanced**. The warning about the monitor on speakers shows in both.
- **Your level** in the compressor and the limiter stays empty while nothing is measured.
- Every pipeline preset sets the same set of values, so none depends on the one before. A speech gate preset sets its
  own sensitivity, saving a preset keeps what you monitor, and a usage profile sounds the same in **Advanced**.
- The six application presets sound different: all lift whispers less, and four have a lower limiter ceiling. Saved
  settings keep their values until a preset is chosen again.
- A running model download can be cancelled with **Cancel Download**.
- A change that is in use but cannot be saved stays in use, and the page says that it could not be saved.
- In the gate dialogs **Muting Style** and **Floor Attenuation** are now **Level when closed**, **Lookahead** is
  **Look-ahead**, and the speech gate's **Fail Policy** is **If detection fails**.
- A failed part of an action and a canvas layout that was not saved are told.

### Recordings and Compare

- Deleting another take keeps the open one playing. Switching **Loop** keeps the play line in place.
- A recording that has no sound or was not deleted says why.
- Loading, an app that does not answer and "no recordings" read differently; so does the list of virtual inputs.
- The measurements are called **Loudest Moment** and **Average Loudness**, and the number of frames is gone.
- A take names what was monitored as the status bar does.
- 16-bit and 24-bit WAV files are written with the scale they are read with, so samples read from a file and written
  again stay the same.
- A take ends and is kept when the microphone is lost or restarted, for example when the device list is refreshed or a
  microphone setting is changed.
- A take that is not complete says why: the microphone stopped or was restarted, it reached 5 minutes, the sample rate
  changed, the disk was too slow or sound could not be written.
- A recording that reaches 5 minutes, or that the disk takes no more sound of, is ended and saved by the app at once.
  Before, the button went on counting while nothing was recorded.
- Both tracks of a new recording stand at the same moment, so switching A/B in Compare no longer jumps by the delay of
  the filters. Older recordings still open, with their offset.
- Refreshing the list keeps the open take.

### Settings files

- The import report names settings in words, under the card title of their node.
- Error messages about settings say what happened. The settings file records the app version that saved it.
- Moving the settings folder also copies a `settings.json` that is a link; very large other files stay behind, and the
  app names them. One copy is kept per upgrade.
- The import report gives clearer reasons: a part that could not be merged, a connection listed twice, a value beyond a
  one-sided limit, and the section **Equalizer presets**. A refused import no longer speaks of a save, and a failed
  version check no longer says the file is from a newer version.
- Loading the settings now warns when the audio devices cannot be listed, when the saved microphone cannot be looked up
  and when a node cannot be reset or switched.
- A damaged settings file, or one with parts that cannot be used, is kept under another name, and a notice names it.
- A save that fails is told and tried again, after 5 s and then less and less often, up to every 5 minutes. A file that
  could not be loaded again is never written. Changes a second running copy made to the file are kept as a copy.
- Importing changes only what the file names; an older file no longer resets the rest. A file without a usable value
  changes nothing, and one that changes the nodes without their wiring keeps the current nodes and wiring.
- An import or usage profile the audio cannot take over is taken back. An import with audio settings the engine cannot
  run is refused.
- A settings file that another program holds for a moment, such as a virus scanner, is read again instead of being set
  aside as damaged. While it cannot be read, nothing is saved over it.
- Changes you make while an import, a reset or a usage profile is applied are no longer lost. A reset or an output
  choice that cannot be saved is refused and changes nothing.
- An import whose wiring would cut your voice off keeps the current wiring.
- The path of the speech detector's model is no longer a setting. Older files that hold it load as before.
- An own equalizer preset whose name the app now uses is kept with a number, such as **Name (2)**.
- A saved microphone that is not connected stays saved. Limiter times set by hand survive a restart.

### HTTP server, logging and diagnostics

- The server takes at most 64 open connections and gives a request 30 s to arrive. A port outside 0-65535 or a route that
  cannot be registered fails the start. Node parameters that are not an object are refused. A part that did not start is
  named.
- A debug capture that cannot finish keeps the audio it has and ends as failed.
- The log is no longer flooded by an error that goes on. A lost microphone is logged without `--dev`, and the app's
  console lines are in the runtime log too.
- Closing the app first finishes the requests in progress. A page that is still open can no longer switch the microphone
  on again or change settings that are not written any more.
- An output, a speaker capture or an event stream that cannot be set up beside a change is told in the answer and the
  log. It was dropped before.
- The levels of a room calibration are saved when it ends. They were lost at the next start when the page was closed or
  asked too early.
- A sound or picture element of a foreign web page can no longer end your headphone monitoring (`Sec-Fetch-Site`).
  Numbers like `1e999` are refused.
- A page of another web server on your computer can no longer use the app: its address must have the app's own port.
- A refused `Host` or `Origin` now reads **Host or Origin not allowed**. A monitor stream that carries no sound ends
  about 1 s after its client leaves. Answers and streams carry `null` instead of `Infinity` or `NaN`. `OPTIONS` also
  lists `HEAD`.
- `/api/audition` refuses a mode that does not fit the selected nodes instead of playing something else.
- The telemetry packet no longer has `dropped_packets`; only the newest packet is kept.
- No other web page can show the app in a frame. A damaged or incomplete request is refused instead of read as empty,
  and flags, modes and ports of the wrong type are refused.
- A list or status that cannot be read answers with an error. A running model download ends when the app closes, and
  downloads are limited in size and time.

### Start, setup and development

- `run` and `setup` refuse mistyped commands and options. The `.sh` scripts send Windows users to the PowerShell ones.
  Setup names the true reason when it rebuilds `.venv`, and each script has one list of supported Python versions.
- `setup --dev` switches on the tracked commit hook `.githooks/pre-commit`.
- `debug.log` is no longer tracked and local state folders are ignored. Unused packages and the lean image option are
  gone.
- CI prints what Pyrefly found before it fails, caches the models by the file that pins them, and checks the frontend in
  its own job.
- The Rust migration guide (`RUST_MIGRATION_GUIDE.md`) is no longer in the repository: the Rust rewrite is a separate
  project.
- The command line prints a node's help once. A node without its description is reported as such. The golden recorder
  runs with `python -m tests.golden.golden_recorder_cli`.
- Much of the code was tidied (shared classes and constants, clearer names), and many tests were added or made able to
  fail.
- `-hl`, `--headless` and `--no-gui` are still accepted and do nothing, without a message.
- The model downloader is now `src/dsp_inference/pinned_model_fetcher`. A download without a pinned hash is refused.
- Offline command line: a node that fails while processing ends the run with exit code 5 and no WAV is written. The
  report path is checked before rendering, and replacing an existing report needs `--overwrite`. A settings file with a
  byte-order mark is accepted; `enabled` and `bypassed` must be `true` or `false`. Argument errors print the usage line.
  A silent reference file counts as no signal, and file names the console cannot encode no longer fail the run.
- Speech gate: a parameter that cannot be stored says so.
- Research notes now describe the features as built. The stale `docs/dsp_research/neural_vad_gate.html` is removed; read
  the `.md` file.
- `run` passes extra arguments to the app unchanged, keeps all output in one log, keeps the saved flags after a stop or
  a failed start, and `stop` also finds an app started by hand. A server that does not end is reported.
- `setup` rebuilds a half-made `.venv`, and test tools and NPU packages are kept up to date. A failed NPU install puts
  the normal packages back or prints the command that does.

### Documentation deck

- Cards and drawings work with the keyboard. The address keeps the page state.
- Empty or failed loading says so, and a failed load can be tried again. Ending a drag outside the drawing no longer
  leaves it stuck.
- Roadmap texts are shown formatted, phases show their goal, ticked items are counted and open ones named. Plainer words,
  and every method is described.
- The decorative knot and its 3D library are gone, which makes the pages much smaller.
- The class graph shows with arrows who uses a class and what it uses, and says what it leaves out. The class list is
  grouped by area and finds a class by its name, task or function.
- Saved links name classes, not positions, so they stay right. Flowcharts run from top to bottom with the text of each
  step, also show functions outside of classes, and draw `finally`, `break`, `with` and inner functions as they run.

Findings and priorities: `docs/reviews/full_tree_review/` (branch `review/full-tree-review`).

## Filters that are not built yet

- **ANC Mic Input** and **ANC Filter** are locked without `--test-env` too: they do nothing to the sound, so they can no
  longer be added, wired or monitored. A saved or imported setup that used them keeps the rest of its chain and their
  stored values.

## Setup and settings folder

- `setup.ps1` / `setup.sh` also download the AI Denoise models, about 31 MB with the speech model, so a fresh checkout is
  ready to use. `run.ps1` / `run.sh` run setup again when any model is missing.
- Setup never deletes or rebuilds a `.venv` that is a link to another folder.
- Linux and macOS keep the settings in `~/.SimplyVoice`. Existing settings are copied there once; the old folder stays as it
  is. Windows is unchanged.

## New look

- New colours, fonts, buttons, switches, setting cards and dialog frames after the Simply Voice design. Its only font,
  Roboto Mono, ships with the app. The game warning window uses the same colours.
- **Graph view**, **Stats**, **Settings** and **Compare** are tabs. The top bar and the settings dialog are gone: level, delay,
  DSP health and the monitored sound are in a status bar, Monitor and Record are round buttons on the graph.
- **Stats** is new: level, headroom, dropouts, echo, compressor and limiter at a glance. Rest the mouse
  on a name to read what it means.
- The status bar shows the **Total delay** of your voice, from the microphone to the virtual input. The first-start question
  now gives the same number for OBS; before, it left out the sound devices. The old `Delay` is called **Filter time**.
- Settings wait for **OK** even while you look at another tab. After an import, OK no longer writes the old values back.
- **Graph view**: larger cards with a coloured header. In a small window the whole graph still fits.
- Right-click a node or the empty canvas for a menu. It replaces the × button on the cards.
- Settings schema 9: saved card positions are moved apart for the larger cards. A layout that no longer fits is arranged in
  signal order. Nothing else changes.
- The equalizer's sliders look like all other sliders.
- An open node dialog no longer jumps back to **Basic** when the app restarts.
- The equalizer card shows the chosen preset instead of always Vocal Boost.
- The add node menu lists nodes that cannot be added in their own section and says why.
- Help, messages, the import report, the virtual input list and the usage question have the new look and fit a small window.
  Messages no longer block the buttons below them.
- **Compare** is a tab of the app. A dialog you opened stays open behind it with its changes. The old `review.html` address
  forwards to it. While a recording plays, the live monitor in the browser pauses.
- In **Compare** the key that switches between A and B is now **T**, no longer **Tab**.
- Window sizes and the preset and mode labels appear only with `--test-env`.
- **Basic** and **Advanced** in a node's settings are now tabs below the title.
- A node's settings are grouped in smaller tabs, such as Detection and Timing. In a small window the live values are a tab too,
  so nothing has to scroll.

## Renamed to Simply Voice

- ResonantAudio, a placeholder name, is now called Simply Voice. Entries below keep the old name.
- Saved settings, presets and backups are copied from the `ResonantAudio` folder to `SimplyVoice` on the first start.
  The old folder stays as it was. To copy again, delete the new folder and start the app.
  Deleting only the settings files resets the app.
- `SIMPLY_VOICE_CONFIG_DIR` and `SIMPLY_VOICE_DEBUG_DIR` replace the `RESONANT_AUDIO_*` variables; the old ones still work.
- Exported files are called `simplyvoice-settings-…`. Files exported by earlier versions still import.

## Voice Presets for the Equalizer (M14 task 14-002, implemented; listening tests open)

- Flat, Radio Host, Voice Clarity, ASMR, Balanced, General Boost, Dynamic Voice, Less Nasal, For Extreme Voices and
  Walkie Talkie replace the seven old presets. **Pitch configuration** fits four of them to low or high voices.
- Changing the curve selects Custom. Own curves can be saved, renamed and deleted; presets can be hidden.
- Reset Defaults keeps your own and hidden presets. If saved presets cannot be read, the file with them is copied first.
- The spectrum behind the curve uses the curve's dB scale and leaves out the output gain.
- Settings schema 8: a chosen old preset becomes Custom, the sound stays the same.

## Live Spectrum behind the Equalizer Curve (M15, implemented; hands-on testing open)

- While the equalizer popup is open, the real voice moves behind the curve: a cyan area after the equalizer and a
  thin gray line before it. **Spectrum** and **View A/B** in the popup header switch them; the browser remembers both.
- Levels are measured in 1/6 octave bands from two FFT lengths and streamed by `GET /api/spectrum/stream`, only
  while somebody watches.

## Visual Equalizer (M14, implemented; hands-on testing open)

- The `eq` node replaces its passthrough stub: 3 to 32 bands, -18 to +18 dB (the bottom removes the band),
  output gain, six curve types in Advanced mode and the monotone spline in Basic.
- The popup shows the drawn curve and the actual response from the backend, shades removed bands, offers
  tangent handles and sends drag updates every 40 ms. The simulated spectrum is gone.
- Settings schema 7: the default curve is flat. A saved curve equal to the old default is flattened once unless
  a preset was chosen.
- After the code review: switching curves with removed bands no longer bangs, tangent handles are heard on a flat
  curve, handles stay reachable and no longer cover points, crowded bands of old saves are spread to 4.9 Hz,
  removals work at low sample rates, and the offline equalizer refuses settings that disagree with each other.
- Bypassing the equalizer no longer clicks. A damaged saved curve starts flat and the file is kept.
- Importing a file with an unusable equalizer curve keeps the current curve and preset and reports the refused values.
- Importing an equalizer curve without a preset name shows it as Custom; a preset name without its curve is refused.
- The presets that set up all filters at once now use the equalizer voice presets, in your pitch configuration.
- The popup says when the curve or the spectrum is missing, and whether no live audio arrives or nobody speaks.

## Licence: AGPL-3.0-or-later for the Python version (2026-12-24)

- The project moves from "Apache-2.0 OR MIT" to **AGPL-3.0-or-later**; earlier published versions keep their old terms. The planned Rust version will be closed source, bought once per major version, without DRM (`LICENSING.md`).
- Third-party licences are listed in `THIRD_PARTY_NOTICES.md`; contributors grant the right to relicense (`CONTRIBUTING.md`).
- The NVIDIA install of Inworld now pins every package and saves Inworld's `LICENSE` and `NOTICE`.

## Shared helpers instead of copies (2026-12-22)

- **New libraries:** `src/common` (background thread, safe file writing, checked downloads, tool commands) and `src/win32` (Windows calls). AI Denoise, the speech gate, audio input and output, settings and the installers use them instead of their own copies.
- **`src/dsp_math`** now holds the click-free dry/wet mixer, the rest-while-silent controller and the load monitor from AI Denoise, and one conversion from milliseconds to samples for all filters.
- **Web app:** one place each for model downloads, reading server values and regular refreshes.
- **All six background services** (live meters, speech events, reconnecting devices, three diagnostics loops) use the shared thread class. Options, presets and numbers from settings and requests are each read in one place.
- **One crossfade class** for the whole app: `ParametricCrossfader` replaces `CrossfadeMixer` when you switch what you listen to. It no longer allocates memory in the audio path.
- Fixed: speech detection could stay off after an audio restart while the detector was busy (`KD-065`).
- Fixed: a background service that was too busy to stop could run twice after the next start (`KD-066`).
- Fixed: a file that is not a DPDFNet model stayed loaded after it was refused.
- Known: Inworld can answer late a few times in the first 6 seconds (`KD-064`).
- The sound is unchanged: all golden vectors are identical.

## M16 AI Denoise (2026-12-22, Tasks 16-001 to 16-007)

The automated tests pass, also live on an RTX 4070 Ti and AMD built-in graphics. Listening and game tests are open. Intel NPU and Mac have never been tried.

- **AI Denoise removes noise** with DPDFNet-8 / DPDFNet-2 on the processor, FastEnhancer-S / -M (MIT, 1 and 2 MB) on a graphics card of any brand or an NPU, or Inworld (high-end NVIDIA). **DPDFNet runs on the processor only**, because it filled graphics cards.
- **Run noise removal on** the processor, any graphics card (also a second one) or an Intel NPU. The panel lists what the computer has and only the models that work there. Inworld can use a chosen second NVIDIA card.
- **Automatic** uses the processor on Windows and times the model for a second at startup, so a weak PC gets the lighter DPDFNet-2.
- **Every model must answer within 10 ms** at startup, Inworld too.
- **Delay** at a 512-sample buffer is about 71 ms with DPDFNet (both models), 41 ms with FastEnhancer-S, 39 ms with FastEnhancer-M and 92 ms with Inworld.
- **One model per session:** the model is chosen at startup and stays loaded; changing it restarts the app after you save. The "processor as last resort" option is gone.
- **AI Denoise sits directly after the speech gate by default**, before the EQ, limiter and compressor. Saved chains keep their order.
- **Noise removal rests while you are silent** when a speech gate comes before it.
- **First start asks "What do you mostly do?"** and sets up the whole chain for one of six kinds of users.
- **Hint for microphones at 24 kHz or less**, such as Bluetooth earbuds in a call.
- **Mac:** Inworld on the Mac's own graphics, without PyTorch.
- **New panel** with engine, strength presets, model downloads (DPDFNet-8 and -2, Apache-2.0, hash-checked) and hardware detection.
- **Game-start warning** in the app's colours with "Dismiss", "Switch to a smaller model" and "Don't show me this warning again". It closes after 30 seconds and never takes the focus from the game. "Warn me when a game starts" is in Application Settings.
- **"Prioritize denoise on GPU scheduler"** in the AI Denoise panel. Like the game warning, it applies only to the card the game uses.
- **Previewing AI Denoise** runs on the processor and does not slow the live noise removal down. **Presets keep the chosen model**: AI Denoise presets and room presets change only the strength.
- **Optional Inworld engine**, installed with `run.ps1 install-inworld` and run in its own process. It works in 20 ms blocks and starts on a busy graphics card instead of refusing.
- **Windows installs `onnxruntime-directml`** (GPU on AMD and NVIDIA) instead of `onnxruntime`; `setup.ps1` removes the old package first.
- **Settings V6.** V5 replaced the RNNoise / DeepFilterNet values by the new denoise set, and V6 moves DPDFNet users from the graphics card to the processor. Before an upgrade the app keeps the old file, for example as `settings.v4.json`, and says so once. To go back to an older build, copy it over `settings.json`; older builds cannot read V6.
- **Settings from a newer version** are no longer called corrupt: the app keeps them as `settings.v<number>.json` and uses the last settings of its own version.
- New commands: `run.ps1 install-npu` / `remove-npu`.
- New library `src/dsp_inference` (ONNX sessions, model files, GPU detection, Inworld process).
- With `--test-env` the node is no longer locked; add it with **+ Add Filter**.
- Wires no longer end beside their sockets after a node is added (`KD-062`).
- Fixed before release: noise removal could stay off after an audio restart while a model was busy, and lost its GPU priority after its process crashed and came back.

---

# v0.1.0-pre-alpha.1 (2026-12-21) - first release

Full release notes for everything since the first commit: [`docs/releases/v0.1.0-pre-alpha.1.md`](./docs/releases/v0.1.0-pre-alpha.1.md). The entries below are the detail log, newest first; the `POC 0.1.0-RC` baseline further down is the older Phase 3 snapshot of 2026-12-04, written before M10, M13 and M04 were finished.

## Phases 1-3 completed and test samples replaced (2026-12-21)

- **Phases 1-3** are marked completed. M13 is done for this scope; the training run, speaker recognition and the push-to-talk scanner stay deferred. The open manual tests moved to `BACKLOG.md`.
- **Test audio**: the recording `real_vocal_raw_48k.wav` is removed from the whole Git history. Six 20 s clips (three clean/noisy pairs, `tests/samples/speaker_*_48k.wav`) replace it; see `tests/samples/README.md`. The clean clips are the reference for the M16 denoise comparison.
- **`KD-061`** logged: the echo canceller resets itself on the new real-speech clips in one closed-loop test (`xfail`).


## CI fix (2026-12-20, `KD-060`)

- **Debug captures**: a finished capture now writes its log entry before it reports `DONE`/`FAILED`; this fixed a race that made one test fail on the Windows CI runner.

## Code review fixes (2026-12-19, `KD-022`, `KD-025` to `KD-059`)

- **Push-to-talk**: no longer pressed again when a bypassed speech gate is switched on in silence (`KD-025`), and released at once when the engine stops while its audio thread is stuck (`KD-026`).
- **Engine**: audio comes back after a device change that hit a stuck audio thread (`KD-027`). The toast now says "Microphone stream stopped. Reconnecting…".
- **High-pass presets** also set Q to `0.707`, and the Q slider can reach it (`KD-022`). Slope help text and labels name the real default, `18 dB/oct`. The node reports an error if its filter rejects a change.
- **Settings**: one invalid saved value no longer changes other values of that node (`KD-028`).
- **Reconnect** waits for the microphone in use, not for one that was lost earlier (`KD-031`).
- **Commands** that time out during a restart can no longer run beside the new audio thread (`KD-033`).
- **Speech gate** comes back closed and empty after a bypass or rewiring: no burst of noise, no old sound (`KD-036`). It stays editable when its saved model file is missing (`KD-039`, `KD-043`, `KD-046`, `KD-050`) and then also uses a downloaded Silero model (`KD-042`), and quick clicks on unavailable detectors no longer block the popup or undo other options (`KD-038`, `KD-048`, `KD-058`). `observe` mode takes effect on a closed gate and switches without a click (`KD-057`). Updates of one node are sent in order, so Cancel cannot undo a newer edit (`KD-051`).
- **Push-to-talk hook**: a release by bypass, stop or fault reports `SILENT` and probability 0 (`KD-052`). Reconnecting clients get a snapshot that continues the numbering and lists released nodes (`KD-054`).
- **Microphone**: after a settings import during a stuck audio thread, audio restarts on the saved microphone (`KD-047`).
- **Solo** of the speech gate uses the downloaded detector without a restart (`KD-034`).
- **Debug captures** keep telemetry for their full length, up to 300 s (`KD-035`).
- **Training tools**: realistic room echo (`KD-029`), safe checkpoint loading (`KD-030`), broken models fail the export check (`KD-032`), no training without speech (`KD-040`), every author credited (`KD-041`), pauses in singing clips are no longer labelled as singing (`KD-044`), PyTorch 2.10 or newer (`KD-045`), no noise scores in the benchmark without noise clips (`KD-053`, `KD-059`), failed validation stops the training (`KD-055`), 8-bit WAV loads without offset (`KD-056`).
- **New**: `WorkerCommandExecutor.m_post`, `AudioNode.m_restore_parameter`. No API or settings format change; golden vectors unchanged.
- Details and evidence: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md).

## Open defect sweep (2026-12-20)

- **Fixed, `KD-024`**: a node that is wired back into the chain, or soloed again, no longer replays old sound; it resumes like after a bypass (`AudioNode.m_resume_after_gap`, `IBypassTransition.m_force_resume`).
- **Fixed, `KD-023`**: `speech_gate`, `input` and `output` fade over `20 ms` when bypassed (worst click `-59.5 dBFS` or better, before `-5.1`). The speech gate still releases push-to-talk at once and never presses it while fading. The bypassed mic input delivers the raw signal after 20 ms (the old rule was "at once").
- **Fixed, `KD-014`**: no response sends an `Access-Control-` header any more, and every `/api/*` route, the monitor stream and recording downloads reject a foreign `Host` or `Origin` with `403`. Reaching the app by a LAN address is refused; `localhost` (also through Docker) works.
- **Fixed, `KD-011` and `KD-007`**: a **↻ Refresh devices** button next to the output list. A device refresh closes the microphone stream on purpose and reopens it by name instead of leaving a dead stream.
- **Fixed, `KD-016`**: the speech gate node card shows `<detector> (fallback)` when the chosen detector's model is missing.
- **Fixed, `KD-012`**: Python `>=3.12`, `onnxruntime` only below Python 3.15. `deepfilternet` (unused) and the Docker Rust build stage are removed; the image builds without them.
- **Fixed, `KD-018`**: the whisper preset resets a raised minimum input level (it kept whispers out whatever the detector said). The compressor gap was measured (whisper `11.3 dB` below speech at `whisperBoost 7`, `7.7 dB` at 12) and is a tuning limit, so `whisperBoost 12` is the advice. The detector-model part was deferred by you with the in-house CNN training run; that detector and its training tools are since removed.
- **Still open**: `KD-008` and `KD-009` (deferred until Phase 5). `KD-001`, `KD-002` and `KD-015` are closed in code; their hardware checks are in `BACKLOG.md`.
- Plan, measurements and options not taken: [`open_defects_sweep_2026-12-20_plan.md`](./docs/plans/open_defects_sweep_2026-12-20_plan.md).

## Click-free bypass for five nodes (2026-12-19, Task 10-002, `KD-021`, `KD-020`)

- **Fixed, `KD-021`**: switching `hpf`, `gate`, `comp`, `limiter` or `aec` off or on no longer clicks, and a node that comes back no longer replays old sound. Both directions fade over `20 ms`. Worst click measured: `-53.1 dBFS` above 1 kHz (before: `0.7 dBFS`).
- **Fixed, `KD-020`**: a high-pass slope change that was still waiting is no longer lost on engine start, reset or a sample-rate change.
- **DSP library**: new `IBypassTransition`, `BypassAction` and `HardBypassSwitch` (`src/dsp_core`), `BypassCrossfader` (`src/dsp_math`), and `AudioNode.m_install_bypass_transition` / `m_prepare_resume`. No API, parameter or settings change; golden vectors unchanged.
- **Logged, open at the time**: `KD-023` (`speech_gate`, `input` and `output` still switched hard) and `KD-024` (rewiring or soloing a node again replayed old sound); both fixed 2026-12-20, see the sweep entry above.
- **Tests**: 1,126 passed / 4 skipped / 3 expected failures (`KD-022`).
- Design, reasons and measurements: [`m10_002_click_free_bypass_plan.md`](./docs/plans/m10_002_click_free_bypass_plan.md).

## M13 finished: model download, push-to-talk hook and own CNN toolchain (2026-12-17)

- **13-001d, health and model**: `GET /api/health` gains an additive `vad` block (per-node backend, `model_loaded`, `vad_fault`, `any_fault`, `model_present`). `GET /api/models/silero` and `POST /api/models/silero/download` (explicit, single-flight, hash-verified; HTTP 409 while running, new `StatusCode.CONFLICT`) fetch the Silero model and its licence; the detectors reload without an audio restart. New panel card **Detector Model (Silero)** with the download button. Heuristic-runner golden vector appended (archive stays append-only).
- **13-003, push-to-talk hook**: `GET /api/hooks/vad/stream` (SSE, up to 8 clients, connect snapshot, edges with increasing ids, 1 s keep-alive), `GET /api/hooks/vad/status`, `POST /api/hooks/vad/test`. `active:false` is sent on bypass, fault, stop, a vanished node and server shutdown so a key never sticks. Every hook route and the model routes refuse a foreign `Host` or `Origin`. The HTTP handler's SSE branch is now one generic function for telemetry and the hook. A built-in PTT key press is not built (decision O2). The panel shows the connected client count.
- **13-002, own CNN**: runtime `MelFilterbank`, `StreamingCmvn`, `ResonantCnnRunner` and backend `resonant_cnn` (cannot be selected until trained weights exist) with a real singing head; training toolchain `tools/vad_training/` (licence-aware manifest, augmenter, Silero teacher, 22,978-parameter causal CNN, trainer, ONNX exporter with parity 1.2e-7, benchmark, CLI `smoke|train|export|benchmark|attribution`). The real training run and the acceptance benchmark were skipped on request (infrastructure only); the detector and its training tools are since removed.
- **Review fixes (first review)**: the detector reload runs through the DSP command executor; the hop queue is flushed on the consumer side and `vad_hops_dropped` resets; hook sequence numbers never repeat per node; ONNX outputs are matched by name.
- **Review fixes (second review, 2026-12-17)**: the push-to-talk key is released when the speech gate is unwired from the chain, and pressed again when it is wired back; a connecting client can no longer get a stale `active:true` snapshot after the release; the Docker runtime image copies `tools/model_fetcher` (it could not start); a rejected popup toggle is reverted, so the untrained CNN backend no longer blocks later edits; the licence is fetched before the model; the model card says when a downloaded model is not in use; detectors are built off the audio thread; a test edge without `hold_ms` releases itself after 500 ms; hook clients get their own 500 ms reconnect hint.
- **Speech gate review (2026-12-19)**: the detector swap after a download never builds a model on the audio thread and never installs a stale one (the prepared runner is handed over with the command); only gates set to the downloaded backend are counted, and "no gate uses it yet" is reported; a gate that already runs the model is not reset; unwiring a gate also clears its decision, so wiring it back in silence cannot press the key; a runner the worker rejects no longer replaces the working one.
- **Planned, deferred (13-005)**: push-to-talk scanner, a standalone app started from the main app that records 10 s before to 10 s after each push-to-talk press with labels (4 h sessions, hourly notice that can be hidden, storage in `%LOCALAPPDATA%\<appname>\labeled-recordings\`). Plan `docs/plans/m13_005_ptt_scanner_plan.md`; built in the last prototype stage with user customisation, CNN training (13-002) and speaker recognition (13-004).
- **Training tool fixes (second review)**: `train` fails when clips cannot be read and reports skipped items; FLAC is supported; noise clips are split like voices and are also negative items; every epoch draws new excerpts and augmentation, including pitch shift and synthetic whisper; NaN validation no longer freezes the first epoch; a failed export keeps the installed model; `benchmark` fails when the model does not load and adds WebRTC VAD, per-SNR and per-style scores and the acceptance gate. The earlier smoke run had no speech labels at all; it now uses an energy teacher, and the held-out F1 rises with training (0.27 after 2 epochs, 0.70 after 40).
- **Tests**: 1,018 passed / 4 skipped on `experimental` (Windows, Python 3.12); the torch tests run in the training venv (41 passed).

## Speech gate counts every VAD hop in live mode (2026-12-14, `KD-018`)

- In the live (async) mode the speech gate now judges every Silero hop: the VAD worker queues each hop's probability, and the gate runs its level check, smoothing and Minimum Speech Time once per hop. Before, it read only the newest hop each audio block and credited it the time of all hops since the last read, so one `32 ms` spike could pass an `80 ms` Minimum Speech Time and real speech hops in between were skipped.
- New telemetry `vad_hops_dropped` counts hops lost to a full queue (expected `0`).
- `KD-018` stays in progress: whispers and false opens on short noises remain. Onset `160 ms` would cut false opens by about `44 %` but needs about `275 ms` lookahead at buffer `2048`, so the reference setup keeps `80 ms`.

## Known defect logged (2026-12-13, `KD-018`)

- `KD-018`: the speech gate stays closed on quiet speech and whispers, so they never reach the compressor, and now and then opens on quiet noise that the compressor then makes loud. Open. Found so far: in the live async mode one Silero hop can pass the Minimum Speech Time when two hops land in one audio block.

## Debug audio captures up to 5 minutes (2026-12-13)

- `POST /api/debug/samples` now accepts `1-300 s` (was `1-30 s`), so a capture can wait for rare events such as the `KD-018` false opens. Long windows need RAM: about `58 MB` per tap per 5 minutes at `48 kHz`.

## M12 second code review fixes (2026-12-14, `KD-019`)

- **Output stays protected on a fault**: if the virtual output or mic input gain stage fails, the block is sanitized, never louder than the gain setting and clipped to full scale (the output also to its `outputCap`). The previous fix passed the raw input through. The limiter's fail-safe now also handles blocks larger than its buffer.
- **Saved settings**: a bad saved value is removed from the settings file at startup and on import, so saving settings no longer fails afterwards. One failing key or node no longer stops the others from being applied.
- **Engine restart**: if the audio worker does not stop within 2 seconds, the engine now reports an error and refuses to restart until it has exited, instead of running two workers on the same state. A lost microphone is still retried.
- **DSP health**: nodes that are disabled or not in the chain no longer mark health as degraded, and the error count no longer drops when audition ends.

## M12 code review fixes (2026-12-13)

- **Peak limiter fails safe again**: if the limiter's safety stage hits an internal error, the block is now hard-clamped to full scale and the fault is counted. Before, the error was swallowed and unlimited audio reached the output with DSP health showing healthy. The virtual output, mic input and passthrough gain/cap stages got the same fix.
- **Saved settings**: `PUT /api/settings` rejects a document with an invalid node parameter (`400`) instead of saving it. Loading an older saved file with one bad value keeps that node's other settings, its on/off state and mode, and lists the rejected key in the hydration warnings.
- **No parameter race while the engine restarts**: node changes made while the engine is stopped or reconfiguring are serialized with the engine's own buffer and sample-rate reset, and a new DSP worker waits for them before taking over (`KD-004` follow-up).
- **DSP health**: resetting the echo canceller, mic input or virtual output now clears a tripped fault state; disabled nodes no longer keep the pill "degraded"; faults in the node copies used for solo/audition monitoring now show as `<node> (audition)`.
- **Health tooltip wording corrected**: the error count is contained node failures plus dropped blocks (the 2026-12-13 tooltip change described it as dropped blocks only).
- **Fewer audio-thread allocations**: the compressor's gain computer works in preallocated scratch (bit-identical output, golden vectors unchanged), and the limiter's fail-safe output reuses its output buffer.
- **Test fix**: the `KD-004` reconfigure race test no longer hides an engine-start failure or leaves its server running.

## Milestone 12 finished (2026-12-13)

- Task 12-002B code review closed. The archived mockup changes were reviewed in their live Vue form; compressor and limiter presets, ranges, Basic macros and telemetry keys match the backend.
- Reworded the top-bar DSP health pill tooltip (the new wording was still wrong; corrected in "M12 code review fixes" above).
- New `MANUAL_TESTING_PLAN.md` Test Case 26 (compressor and limiter A/B captures, `Scream Blocked` badge, `KD-005` live re-test), deferred to `BACKLOG.md` "Finish testing compressor and limiter (M12)".

## KD-004 residual hardening (2026-12-12, M12 Task 12-003)

- **Atomic parameter batches for every node**: a settings batch with one bad value is now rejected before anything changes, for the noise gate, echo cancellation, mic input and virtual output too (compressor, limiter, high-pass and speech gate already did this). Before, the earlier values in the batch applied for a moment and were then restored.
- **Standing contract test**: `tests/test_dsp/test_parameter_batch_atomicity_contract.py` runs over every implemented node in the catalog; a new node must add a row or the test fails.
- **Engine race audit**: mic/buffer reconfigure, loopback arming and retargeting, loopback sample-rate changes and gate calibration were probed under live audio (`tests/test_api/test_live_engine_reconfigure_race_api.py`, `tests/test_audio/test_loopback_rearm_race.py`). No race reproduced, so no engine code changed. Findings are recorded under `KD-004` in `KNOWN_DEFECTS.md`.
- The limiter `reactionMode` echo heuristic stays as a documented limitation.

## Backlog for deferred manual tests (2026-12-12)

- New [`BACKLOG.md`](./BACKLOG.md): finished work whose manual hardware tests the maintainer deferred (M04 telemetry and logging, `KD-017` mic replug recovery). Such work is marked finished; bugs found later are reported as GitHub issues and the item is tagged **Manual testing failed**.
- README no longer lists pending manual checks.

## Microphone unplug and replug recovery (2026-12-12, `KD-017`)

- The backend now notices when the microphone stops delivering audio (unplugged, disabled or taken by another app): after two checks in a row without a processed block it stops the engine with the new status `INPUT_LOST` instead of claiming `RUNNING`.
- A new `InputReconnectPass` on its own reconnect thread then refreshes the device list, finds the microphone again by name (its device index may change) and restarts the engine on it. Checks run every 2 s and back off to 30 s while the mic is away. No app restart is needed.
- The webapp shows a toast when the mic is lost and when it is back; `/api/health` and `/api/state` report `INPUT_LOST`; the runtime log gets `DEVICE` entries.
- `AudioEngineService.m_stop()` takes an optional end status, and `m_reconfigure()` restarts an engine whose mic was lost. `OutputReconnectSupervisor` takes an optional thread name.
- Manual check: `MANUAL_TESTING_PLAN.md` Test Case 25 (deferred, see `BACKLOG.md`).

## M06 second review fixes (2026-12-12)

- **Monitor output device**: device changes now run one at a time, so switching back to a device while an earlier switch is still pending can no longer leave the monitor on the wrong device. No fallback toast for a device you already left.
- **Identical output devices**: the " (2)" suffix now skips names already in use.
- **Browser monitor stream (server)**: the flush mark is the ring's own write cursor (new `SpscRingBuffer.m_get_write_position()` / `m_skip_to()`), so a flush can no longer drop one fresh block or keep one stale block. Overrun/underrun counts restart at each applied flush.
- **Known defects**: logged `KD-017` (the backend does not recover when the microphone is unplugged and plugged back in).
- **Not done**: storing the output device ID next to its name so a saved choice survives reordering and unplugging. That changes the settings format and needs a plan.

## M06 code review fixes (2026-12-12)

- **Monitor output device (Task 6-004)**: a failed `setSinkId` no longer forgets the chosen device; the next Monitor start retries it, an older failed request can no longer undo a newer choice, and the fallback toast shows once per choice.
- **Missing monitor device**: the "not found" toast shows once per browser tab instead of on every reload and settings import; it no longer claims "Show device names" will fix a device that is not connected.
- **Identical output devices**: duplicate names get a ` (2)`, ` (3)` suffix so each one can be picked.
- **Browser monitor stream (server)**: flushes from the HTTP thread now only raise a flag; the stream thread skips the queued samples itself, so the DSP thread's write position is never reset under it, and a superseded stream session can no longer read samples meant for the new one.
- **Docs**: `DSP_SPECIFICATION.md` now states the current Worklet limits (target 768 / cap 1536 since the M13 latency requirement).

## M04 marked finished (2026-12-12)

- M04 (Tasks 4-001, 4-002, 4-003) is marked completed in `POC_DEVELOPMENT_PLAN.md`. The manual hardware checks (Test Case 22, Test Case 24 and the Test Case 17 restart leg) moved to the backlog item **"Finish testing telemetry and logging"**.

## One-command setup and run scripts (2026-12-12)

- **`setup.ps1` / `setup.sh`**: these find Python 3.12–3.14; on Windows they install Python 3.13 with `winget` if none is found. They create or rebuild `.venv` (an unsupported Python such as 3.11 or a broken venv is replaced) and install `requirements.txt` without `deepfilternet` (`KD-012`). They download the Silero model only when no verified copy exists, then check that onnxruntime opens it. They can be run again safely. `--dev` adds the test tools and `--rebuild` forces a new `.venv`.
- **`run.ps1` / `run.sh`**: `start` (default), `stop`, `restart`, `status` and `logs [--follow]`. `--test-env` starts the usual `main.py -w 8765 -hl --test-env`; without it the server runs `main.py -w 8765 -hl`, as the README describes. `restart` reuses the saved flags and runs setup first if the requirements changed or the model is missing. `status` shows the speech-gate backend. State and console logs are kept in the git-ignored `.run/`. The server runs in the background and its output is not tailed; `stop.ps1` / `stop.sh` stop it. Tested on Windows PowerShell 5.1 and Ubuntu 24.04 (WSL).
- **Why**: the workbench PC ran the loudness heuristic instead of Silero because the model had never been downloaded there, so snaps and keyboard clicks opened the speech gate (`KD-016`).
- `.gitattributes` keeps LF line endings for `*.sh`.
- **Workbench follow-up**: `setup.ps1` used to show only `Traceback (most recent call last):` when the final check failed (a Windows PowerShell 5.1 stderr quirk). It now prints the whole Python error. It also installs the Visual C++ runtime that onnxruntime needs (`Microsoft.VCRedist.2015+.x64` via winget) when the runtime is missing or the import fails with `DLL load failed`, then runs the check again.

## Buffer size slider (64–8192) & per-microphone auto-matching (2026-12-10)

- **Expanded buffer size presets**: `BufferSizePreset` (`src/audio/enums.py`) now supports all 8 power-of-two block sizes (`64, 128, 256, 512, 1024, 2048, 4096, 8192`, `1.33 ms`–`170.67 ms` at 48 kHz).
- **Dynamic ring scaling for large blocks**: `AudioEngineService` (`in_ring` sized to `max(4096, 4 × block_size)`), `HardwareOutputStreamService` (`32768` for `8192`-sample pushes), `BrowserAudioStreamService` (`MONITOR_RING_CAPACITY = 32768`), `LoopbackReferenceService` (`RING_CAPACITY = 65536`), and `MonitorRingWorklet` (`cap = 65536` with dynamic prime/max-queue scaling) now operate cleanly at up to `8192`-sample blocks without overruns or deadlocks.
- **Per-microphone automatic buffer matching**: `DeviceDiscoveryService` and `AudioDeviceInfo` parse PortAudio input latency periods (`default_low_input_latency` / `default_high_input_latency`), compute `recommended_buffer_size` via `BufferSizePreset.s_ForLatency` (e.g. `512` samples for a `10 ms` WASAPI shared-mode mic), and expose `default_input_latency_ms` / `recommended_buffer_size` on `GET /api/devices`. Switching the microphone in Global Settings (`#cfg-mic`), the Mic Input panel (`#input-mic-select`), or via `PUT /api/global` (without an explicit `buffer`) automatically adopts that microphone's recommended buffer size while preserving full manual override afterward.
- **Buffer Size slider UI**: replaced the 3-item dropdown in `GlobalSettingsModal.vue` with an 8-step discrete slider (`#cfg-buffer`), clickable step ticks, and a per-value **Choose when / Avoid when** trade-off card (`bufferSizePresets.ts`).
- **Fixes `KD-015`** (workbench mic static and crackle from `in_ring` overruns at 128-sample blocks). Landed on `main` and pushed on 2026-12-12; until then it existed only on the local branch `feat/buffer-size-slider`.
- **Backlog note**: recorded the future **"Debug My Audio"** interactive diagnostic assistant idea in `POC_DEVELOPMENT_PLAN.md`.

## M04 · Live telemetry stream, static runtime log and `--dev` / `--telemetry` debug probes (2026-12-10, plans `m04_telemetry_stream_plan.md` v3.0 and `m04_003_debug_probes_plan.md` v1.2)

- **Telemetry stream (Tasks 4-001/4-002)**: `GET /api/telemetry/stream` pushes the snapshot packet at 30 Hz in a versioned SSE envelope (`TelemetryStreamService`, `SseClientRegistry`/`SseClientChannel`, `SsePacketSerializer`; max 8 clients, 5 s write timeout, 15 s keep-alive), plus `GET /api/telemetry/stream/status`. `HostOriginGuard` (`localhost`/`127.0.0.1`/`::1`/`--http-host`) answers 403 to foreign `Host`/`Origin`; the stream sends no CORS header. The webapp's `TelemetryStreamClient` uses one `EventSource` per page (closed while hidden), applies packets once per animation frame and falls back to the 160 ms snapshot poll after 3 errors, retrying every 10 s. Wildcard CORS on the older routes is logged as `KD-014`.
- **Runtime log (Task 4-003)**: one static `RuntimeLog` (`s_Debug`..`s_Critical`, `src/diagnostics`) keeps entries in RAM (staging list while writing), writes the standard logging layout every 10 s and at graceful exit to the untracked `debug_probes/logs/` (10 MB x 5, created lazily). Without `--dev` only DEBUG/ERROR/CRITICAL are kept (with call stacks); `--dev` keeps everything and enables `/api/debug/status`, `/api/debug/log/tail[/<n>]`, `/api/debug/mark`. API requests are logged (5xx always), `EngineStatusProbe` reports engine/device/ring changes and new DSP errors.
- **DSP-library logging**: `DspLog` in `dsp_core` (control paths via an installed sink; calls on the real-time thread are parked) and a lock-free event ring for the audio path (`DspLog.s_RtEvent` / `s_RtException`, `DspEventCatalog`, `DspEventDrain` with per-(event, node) rate limiting). `AudioNode` now reports every contained exception with its full traceback and every circuit-breaker trip; `ScratchBuffer` reports audio-thread reallocations; `RtLogCallScanner` fails the build on blocking log calls in `m_process` call chains. The offline CLI gains `--verbose` (`CliDspLogSink`).
- **`--telemetry` (EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK)**: 10 Hz telemetry trace plus agent-requested bit-exact float32 captures at any node (`POST /api/debug/samples`, `IAudioTapSink`, `Float32WavFileWriter`, 1-30 s, 8 taps, 500 MB retention) with a risk banner, `--help` text, status field and manifest warning. `--debug-dir` / `RESONANT_AUDIO_DEBUG_DIR` move the output; docker-compose mounts `./debug_probes`.
- **Code review**: `/code-review` (medium) found 8 issues, all fixed with regression tests: the event drain no longer takes a parked exception for non-exception events and is serialized by a lock, captures write files outside the lock, a thread only clears its own real-time mark, installing a sink discards stale ring contents, NaN/infinity in telemetry become `null`, a launcher only tears down the logging setup it installed, and a note explains the Host allow-list on wildcard binds.
- **Debug quality fixes (after the first live run)**: output-sink status and underruns, DSP deadline misses (`deadline_miss_count`, `max_dsp_us` in the telemetry packet), gate open/close edge events, log timestamps with UTC offset, device and library facts in the log, 30 s log pre-roll and a completion entry for captures, quieter scratch-buffer reporting (details in `docs/plans/m04_003_debug_probes_plan.md`).
- **Debug follow-ups (entry 027)**: speech-gate open/close edge events; `ProcessLoadProbe` (process CPU share and garbage-collector pauses in the log and as a `load` block in every trace line); drained events keep the time they happened; `message` / `category` / `component` are positional-only in `RuntimeLog.s_*` / `DspLog.s_*` so log fields can no longer collide with parameters (the bug the probe hit).
- **Tests and docs**: 867 passed / 6 skipped (was 751); new architecture rule, `tests/conftest.py` keeps probe output out of the repo; ARCHITECTURE section 6a/6c, GUI/DSP specs, README, CONTRIBUTING (*Logging and debugging with probes*), AGENTS.md, manual Test Cases 22 and 24, both plans marked done with Deviations. Pending on hardware: TC22, TC24, TC17 restart leg.

## Docker audio bridge review fixes & docs refresh (2026-12-10)

- **Docker**: the ALSA → PulseAudio bridge is now opt-in. The runtime image stages the pulse config in `/etc/resonant/asound-pulse.conf`, and the entrypoint copies it to `~/.asoundrc` only when `PULSE_SERVER` is set. Without a pulse server (default compose, CI, test image) there is no global `/etc/asound.conf` and no libpulse connect noise. `libasound2-plugins` moved from `base` to `runtime`, so the test image no longer pulls in its ffmpeg/JACK dependencies.
- **WSLg override**: new `docker-compose.wslg.yml` sets `PULSE_SERVER=unix:/mnt/wslg/PulseServer` and mounts `/mnt/wslg` for `app` and `app-test-env`. Before this, the bridge never activated under `docker compose up`.
- **Recordings volume**: the `resonant-recordings` volume is now mounted at `/app/recordings`, where the app actually writes takes. Before, it was mounted at the unused `/data/recordings` and takes were lost on rebuild.
- **Cleanup**: the runtime stage comment now names the Vue webapp, and the `tests` service no longer mounts the legacy `./design` directory.
- **Docs**: README rewritten (status, implemented vs. planned features, real CLI flags, Docker, quality gates, roadmap); CONTRIBUTING updated (Python 3.12–3.14, repo URL, CI matrix, subject-only signed commits, PR checklist). Phase 1–3 plan/research/deck gap closure (branch `docs/phase1-3-gap-closure`) merged into `main`. Open questions of the M04, 12-003, 13-001d and 13-003 plans decided (implementation approval still pending).

## App start: the audio engine runs from startup (2026-12-10)

- `ApplicationLauncher.m_start` starts the audio engine after settings hydration and routing, so the microphone is read and every enabled output (virtual input, server monitor) gets audio the moment the server starts. Before, the engine started only when the monitor or a recording was first enabled. A failed start (no microphone) is a settings warning, not a startup failure. The launcher takes an optional `stream_factory` (tests pass a mock). Live: `engine_status` RUNNING 8 s after start, master streaming into `CABLE Input`.

## M21 · Output routing robustness (2026-12-09, plan `m21_output_routing_robustness_plan.md`)

- **Write gate**: settings replace/reset/import, `PUT /api/output-routing`, device refresh and reconnect share one lock, so a settings save can no longer write back a stale routing snapshot over a concurrent routing change.
- **Atomic refresh**: `DeviceController(refresh_guard=OutputRoutingController.m_run_refresh)` closes the sinks, rescans and re-opens them as one step, re-opening even when the scan fails.
- **Sticky stop**: a stream the device stopped is closed and kept as a retryable `error` (`m_check_stream`), and pushes stop until it re-opens.
- **Automatic reconnect**: `OutputReconnectSupervisor` re-opens failed or stopped sinks every 2 s, backing off to 30 s. A device first plugged in after startup still needs a restart (`KD-007`).
- **Tests**: T-ORR-01 – T-ORR-06 (`test_output_routing_robustness.py`, `test_output_reconnect_supervisor.py`).

## M21 · Review fixes for 1bc5da44 (2026-12-10)

- **Stream service**: a status read no longer closes a stream (a stop is confirmed over 2 reconnect checks); the hard-skip limit is clamped below the ring capacity so pushes of 2048+ samples still trim instead of overrunning; a buffer-size change re-targets the output fill on the next apply; the status exposes `retryable` (T-HOS-14 – T-HOS-20).
- **Reconnect shutdown**: the supervisor keeps its thread until it exits and never starts a second one beside it; `OutputRoutingController.m_shutdown` closes the sinks under the write gate, so no reconnect pass or routing write re-opens a sink after shutdown (T-ORR-07 – T-ORR-09). Backoff docstrings now state that the wait doubles after any pass with attempts.
- **Reconnect button**: the picker's **↻ Reconnect** shows only when the server reports the sink `retryable` (failed open or stopped stream), never for missing or recording devices; the missing-device hint now says to connect the device and restart ResonantAudio.

## M21 · KD-010 sawtooth-free output fill estimate (2026-12-09, plan `m21_output_fill_estimator_plan.md`)

- The output ASRC now feeds its PI loop a fill corrected by the elapsed fraction of the device period (`ConsumerPhaseFillEstimator`, Adriaensen 2012). The callback publishes its read time under a seqlock; the service takes an injectable clock.
- Simulation with 10 ms mic and device periods: worst drift error 4–7 ppm (was up to 1453 ppm), minimum post-read margin ≥ 10.3 ms (was 5.2 ms), 0 xruns.
- **Tests**: T-CPF-01 – T-CPF-03, T-HOS-13; existing output simulations run on `VirtualClock`.

## M21 · Task 21-002A verification fixes (2026-12-09, plan v1.3 §12)

- **Low-rate mics**: the output push renders any block length in chunks of at most 256 samples, so a 16 kHz or 8 kHz mic (384–1536 samples per engine block) no longer breaks the sink.
- **Stall guards** (`loopback_clock_sync.md` §4): the callback primes at the target plus half a device period and push and trims any excess. The PI integrator is held while unprimed, the smoothed fill is re-seeded after underruns and hard skips, and a ring over-filled past max(4096, 8 pushes) is trimmed back (`hard_skips`, counted as dropouts). The device stream asks for the WASAPI period (`blocksize` 0). Live, the start-up drift excursion fell from −5000 ppm held for 10–20 s to −850 ppm settling within 10 s, and a producer stall now costs one re-prime.
- **Routing consistency**: settings saves without routing keys keep the routing, reset and import re-apply it to the open sinks, re-applying keeps an open stream, and a device refresh closes and re-opens the sinks around the PortAudio re-init.
- **Status**: a recording device reports `error` with the reason, and so does a stream stopped by the device. The picker gains **↻ Reconnect** and an accurate hint for missing devices.
- **Tests**: T-HOS-07 – T-HOS-12, T-FLD-01, T-API-05 – T-API-07 (new `test_hardware_output_stream_guards.py`, `test_output_routing_sync.py`).
- **Known defect**: `KD-007` (`POST /api/devices/refresh` stops the microphone stream).

## Docs, research & plan closure for Phases 1–3 (2026-12-09)

- **Plans**: as-built plan documents and deck Plan-tab data for M01, M02, M03, M05, M06 (6-001..6-003), M07, M08, M09, M11 (11-001, 11-002, 11-003), M12 and M13 (13-001/b/c); new plans in review for M04 (SSE telemetry), M12 Task 12-003 (KD-004 residuals), M13 13-001d (health/model API), 13-002 (own CNN) and 13-003 (VAD hook); Task 6-004 plan v1.2 (implemented, close-out open). Index: `docs/deck_data/plans/index.json`.
- **Research**: new `docs/dsp_research/` files (telemetry streaming & metering, ring buffer & resampling, DAG & audition crossfade, mic/virtual-output conditioning); DOI/URL/code-path audit of the AEC, loopback, gate, dynamics, metering and VAD files (wrong DOIs fixed for Soo & Pang 1990 and Habets 2009, unresolvable JAES DOI replaced by the AES library entry, 40+ stale code paths corrected, dead links removed).
- **Specs & registers**: DSP/ARCHITECTURE/GUI specifications, KNOWN_DEFECTS and MANUAL_TESTING_PLAN (Test Cases 21–23, test count 698/11) brought in line with the code; SSE streams documented as planned, not existing.
- **Docs deck tooling**: roadmap status parser (yellow marker = in progress, no 12-item cap), `--verify` also checks `milestones.json`/`phases.json` against the POC plan and the `docs/plans/deck_data` copy, stricter `PlanDataValidator`, several plans per milestone with task chips in the Plan tab.

## M13 · Neural Speech Gate `speech_gate` — implemented 2026-12-06..08 (commits 810f3923, a6976580, 33a93314)

- **Node**: Silero v5 ONNX and heuristic runners on an async worker, probability smoother, 5-state gate with click-free fades, default-chain placement after `hpf`, webapp panel with live card; model is fetched, never bundled.
- **13-001b**: minimum voice level (`minLevelDb` −50 dBFS, 6 dB hysteresis), close delay, input level meter, Minimum Speech Time (`onsetMs`).
- **13-001c**: onset protection — gate lookahead 0–50 ms (chain default 20), speech-gate lookahead 20–4000 ms (default 120); latency budget 80–160 ms.
- **Later built**: health/model API (13-001d), own CNN runtime and toolchain (13-002) and the multi-client hook (13-003) landed 2026-12-17 (see *M13 finished*, 2026-12-17, above).

## M06 · Task 6-004: monitor output device selection (commit a6ca8535)

- Webapp monitor output routing (`setSinkId`) fixing KD-006; live check (Test Case 19) and code review pending.

## M21 · Task 21-002A: stream the main output into an existing virtual input (2026-12-08)

- **Virtual inputs**: `VirtualCableDetector` auto-detects virtual-mic feeds (VB-Audio CABLE/Hi-Fi, VoiceMeeter inputs, Virtual (Audio) Cable, Virtual Mic, SteelSeries Sonar Microphone, Steam Streaming Microphone). Listening sinks (Sonar Chat/Gaming/Media, Steam Streaming Speakers) are not flagged. Users can flag any other device (`user_virtual_outputs`, max 16). Virtual inputs are dropped from the AEC loopback reference list.
- **Server-side output**: `HardwareOutputStreamService` streams the master output into the chosen device. A PI fill-level loop (`FillLevelDriftController`, `src/dsp_math/`) drives the `VariableRateResampler` on the DSP worker. The PortAudio callback only copies (mono → every channel, no allocation) and primes to a 20 ms fill. `HardwareOutputBus` holds the master sink and a server **monitor** sink (`MonitorOutputTarget.HARDWARE_DEVICE`).
- **API**: `GET/PUT /api/output-routing` (`master_output_device`, `monitor_output_target`, `monitor_device_name`, `user_virtual_outputs`, live status). `/api/devices` outputs gain `is_virtual` / `virtual_source` and a `virtual_outputs` list. Routing persists in global settings and is applied at startup. The default destination is None, and the legacy `VB-Cable In` value reads as None.
- **D6**: the monitor is no longer muted during Rec A/B. Browser or server monitor, the cable stream and recording run together.
- **Webapp**: Output node **Stream Into Virtual Input** picker with live status; **＋ Add a new virtual input…** dialog with a large notice and confirm-on-click for recording devices; Settings monitor dropdown split into *Through this browser page* / *Directly from the server*.
- **Tests**: 23 new tests (detector, drift loop, output service including no-allocation, bus, engine master/monitor during recording, routing API, smoke). Manual Test Case 20 added (hardware run pending).

## M10 · High-Pass Filter node (`hpf`) — implemented 2026-12-07

- **New node** `HighPassFilterNode` (`src/dsp_nodes/highpass/`): Butterworth 6 / 12 / 18 / 24 dB/oct with exact −3.01 dB at the cutoff, cutoff 20–300 Hz, Advanced-mode `qFactor` 0.5–2.0 using a dominant-stage law (|H(f_c)| = Q), zero latency, float64 coefficients and state. Presets `close` (85 Hz, 18 dB/oct, default), `far` (65 Hz, 12 dB/oct) and `heavy_desk` (110 Hz, 24 dB/oct).
- **Click-free live changes**: cutoff and Q are smoothed (τ = 10 ms, cutoff in log2) with coefficients rebuilt every 32 samples only while moving. Slope changes use a 20 ms equal-gain crossfade from the warm cascade to a cold one, with a pending-slope latch. Measured worst-case HF click energy: −51.7 to −59.3 dBFS, against −33.2 to −38.4 dBFS for an abrupt switch.
- **Reusable DSP in `src/dsp_math/`**: `HighPassSosDesigner`, `ParametricCrossfader`, `SmoothedHighPassCascade`, `HighPassSlopeCrossfader`; `BiquadSosCascade.m_set_sos` now updates same-shape coefficients in place (`m_get_section_count()` added); `ParameterSmoother.m_advance(count)` added. Existing golden vectors are byte-identical.
- **Pipeline**: `hpf` is implemented in `DefaultNodeCatalog` and therefore unlocked in `--test-env`; the test chain is now `input → aec → gate → hpf → comp → limiter → output`. Settings import/export validates `hpf` fields (`HPF_FIELDS`).
- **Webapp**: `hpf.close` / `hpf.far` preset labels reworded (text only; an 85 Hz high-pass does not correct proximity effect).
- **Tests**: 40 M10 tests (designer, crossfader, smoother, cascade, node, phase-swept transients, API), 32 appended golden arrays (116 total), HPF smoke test, CLI WAV round-trip, plan-data validator. Manual Test Case 18 added (hardware run pending).
- **Docs**: research dossier rev. 2 (audited), plan v2.2 as-built, docs-deck **Plan** tab (`#/milestone?m=m10&tab=plan`) backed by `docs/deck_data/plans/` and validated by `PlanDataValidator` in `docs_extractor --verify`.

---

# POC 0.1.0-RC · PRE-ALPHA — Phase 3 baseline (M01 → M13)

This entry is a **cumulative project baseline**, not an increment over a previous release: every milestone
from the first commit (2026-11-03) through the end of Phase 3 — plus the one Phase 5 slice that was pulled
forward and landed (§1.15, Task 21-001A) — what each one was supposed to prove, what it
actually delivered, how it deviated from the original plan, and what the POC is expected to be capable of
once Phase 3 is fully implemented.

| | |
| :--- | :--- |
| **Tag** | `v0.1.0-rc` — display **"POC - 0.1.0-RC - PRE-ALPHA"** |
| **Date** | 2026-12-04 |
| **Baseline** | `main` @ `aaa5c611` · package `resonant-audio` `0.1.0` · settings `schema_version` **4** |
| **History** | 98 commits (85 non-merge) since `5dfe4593` (2026-11-03) |
| **Automated** | **522 / 522** tests · 19 smoke · 4 integration · 7 architecture guards · 84 golden arrays |
| **Static** | Ruff `0` · Pyrefly `0 errors / 0 warnings` (pre-commit, GitLab CI, Docker) · `node --check mockup.js` clean |
| **Manual** | `MANUAL_TESTING_PLAN.md` TC1–TC13 + TC16 + TC17 live-verified on hardware; TC14/TC15 and the KD re-tests open |
| **Audience** | Internal testers only — no installer, no packaging, no virtual cable, Windows only |

**One-line identity:** a real-time Windows vocal-processing engine in Python — hardware microphone in,
user-rewireable DSP node graph, processed audio out — driven and auditioned from a live browser workbench
over an embedded HTTP control API, with **5 of the 6 core vocal effects implemented** (Input, AEC + Dereverb,
Gate, Compressor, Limiter), every filter grounded in a cited research dossier, and the whole control plane
hardened for concurrent live editing while audio is flowing.

**Suite growth across the project** (a proxy for how the safety net was built up rather than bolted on):
`127` at M09 close → `148` at M11 → `163` at M11.1 → `317` / `325` / `330` through M12 Tasks 12-000/001/002 →
`434` after the 12-002B single-writer executor → `447` after the mockup UI sync + `dsp_health` →
`470` after the M12 golden/CLI/API/smoke test deliverables →
**`522`** after Task 21-001A settings export/import (`+52`, 2026-12-04), with the pre-existing 48 golden arrays
byte-identical throughout.

---

## 1. Milestone-by-milestone capability baseline

Each milestone below states (a) what it had to prove, (b) what is actually shipped and verifiable at this
commit, (c) how it was verified, and (d) how it diverged from the original 2026-11-03 plan.

### M01 — Project Scaffolding, Dev Toolchain & Base Contracts 🟢

**Had to prove:** that the SOLID/return-type discipline could be enforced mechanically from day one, so that
later AI-generated code could be reviewed by structure rather than by reading every line.

**Shipped:**
- Package tree `src/{api,audio,config,dsp,dsp_core,dsp_graph,dsp_math,dsp_nodes,dsp_output_controls,dsp_cli,hardware,mcp,scripting,visualizer}` plus `tests/`, `installer/`, `design/mockup/`.
- `pyproject.toml` — project metadata, `requires-python >= 3.10` (3.12 is the enforced CI target), runtime deps (`sounddevice`, `numpy`, `scipy`, `onnxruntime`, `deepfilternet`, `psutil`), pytest markers (`smoke`, `integration`), Ruff rule set (`E,W,F,I,N,UP,B,A,C4,SIM,ARG`), Black and mypy configuration.
- `src/dsp_core/` base contracts: `AudioNode` abstract class (`node_id`, `name`, `enabled`, `config_mode`, `process()`, `set_parameter()`, `get_parameters()`, `get_telemetry()`, `reset()`), `ServiceResult[T]` status container mirroring Rust's `Result<T, E>`, `StatusCode`, `NodeTelemetry`, `NodeMeta`, `NodeIds`, `NodeRegistry`.
- Toolchain sanity tests (`tests/test_packages.py`, `tests/test_toolchain.py`).

**Verified by:** package-import smoke tests, subclass-enforcement and bypass tests, black-box parameter tests.

**Plan deviation:** the original M01 promised `pytest`/`ruff`/`mypy`; the enforced type gate later became
**Ruff + Pyrefly** (`71437af8`, `93ebdc1f`), and the flat `src/dsp/` tree planned here was later dismantled into
the layered library set (M12-era S0–S4 track). The original "M01" also carried no architecture-guard idea at
all — those tests arrived with the refactor.

**Unlocked capability:** nothing audible — but from here every subsequent class is reviewable under one rule set.

### M02 — Embedded HTTP API Server & Static Mockup Host 🟢

**Had to prove:** that a browser workbench can *be* the application's GUI, with no native toolkit in the loop.

**Shipped:**
- `HttpControlServerService` (`src/api/server.py`) — threaded HTTP server with `NOT_INITIATED` default status, clean start/stop lifecycle, serving `design/mockup/index.html`, `mockup.js`, `style.css` on `http://127.0.0.1:<port>`.
- CLI contract in `main.py`: `-w`/`-h`/`--http` (port), `-hh`/`--http-host` (bind), `-hl`/`--headless`/`--no-gui`.
- `ApiRouter` / `ApiRoute` / `HttpMethod(Enum)` regex dispatcher (`/api/nodes/<node_id>` → named groups), JSON serialization, CORS headers, typed controllers (`HealthController`, `StateController`, `NodeController`, `GraphController`, …) each returning `ServiceResult[dict]`.
- Endpoints: `GET /api/health`, `GET /api/state`, `PUT /api/global`, `POST /api/monitor`, `GET /api/devices`, `PUT /api/nodes/<node_id>`, `POST /api/graph/edges`, `POST /api/audition`, `GET /api/telemetry/snapshot`, `/api/recordings/*`.
- Static-asset path-traversal guard.

**Verified by:** server startup/shutdown and MIME tests, malformed-JSON rejection, unknown-node 404s, CORS,
manual TC2 (CLI help), TC3 (launch + browser render), TC5 (path traversal rejected).

**Plan deviation:** this is where the project pivoted. Original M02 was *"Non-Functional Workstation GUI Shell
& Dark DAW Theme"* built on **Dear PyGui** (`src/ui/app.py`, `theme.py`), with M03 = `dpg.add_node_editor`
canvas and M04 = settings modal + inspector dock. All four of those native-GUI milestones were replaced by
one web-bridge milestone; the HTML mockup that had been a design artifact became the real front-end
(`beb588c8` → `0c245a92`).

**Unlocked capability:** open a browser and manipulate the pipeline that a Python process is running — the
foundation for every live test in the rest of the plan.

### M03 — Local User Settings Storage, State Store & Mockup Sync 🟢 *(pulled forward from original M20)*

**Had to prove:** a hand-tuned pipeline survives a restart, a crash and a corrupt file.

**Shipped:**
- `src/config/schema.py` — `UserSettingsDocument`, `GlobalSettingsModel`, `NodeSettingsModel`, `NodePosition2D`, `UiWindowSettings`, `DefaultSettingsFactory` mirroring the mockup defaults, bounds clamping, `SettingsSchemaMigrator` with sequential **V0 → V4** upgrade and a hard refusal of any future version.
- `src/config/storage.py` — `SettingsPathResolver` (`--config-dir` > `RESONANT_AUDIO_CONFIG_DIR` > OS Local AppData), `ISettingsRepository`, `LocalJsonSettingsRepository` (temp write + `fsync` + `.bak` rotation + `.corrupt.*` quarantine), `InMemorySettingsRepository`.
- `src/config/state_store.py` — `PipelineStateStoreService` (global-vs-local Basic/Advanced mode propagation, 250 ms debounced layout saves, immediate flush on shutdown) and `SettingsRuntimeHydrator` (4-tier mic matching by name + host API, DAG/node restore, safe `monitor_enabled=False` boot).
- `SettingsController` + `GET|PUT /api/settings`, `POST /api/settings/save|reset`, `GET|PUT /api/layout`, CLI `--config-dir` / `--no-persist`, hydration-first `Phase2WorkstationBridge.init()` in the browser.
- **Added 2026-12-04 (Task 21-001A, pulled forward from M21 — see §1.15):** `GET /api/settings/export` and `POST /api/settings/import`, so a settings document can now leave the machine as a file and come back from one a human edited.

**Verified by:** roundtrip serialization, bounds clamping, migration and future-version guards, first-boot
defaults, atomic `.bak` rotation, corrupt-primary recovery, path priority, concurrent writes, mode-propagation
and debounce coalescing, unplugged-mic fallback, end-to-end HTTP restart persistence, reset-to-defaults, 400
handling (TC4-001 suite; `tests/test_config` **80 tests** observed on `main` @ `aaa5c611` — **42** at M03's close,
plus the **38** config-side tests Task 21-001A added in §1.15).

**Plan deviation:** the original plan had *no* settings-persistence milestone — only "Graph Topology & Preset
Save/Load" at M20 (`src/config/presets.py`). Losing a hand-built pipeline on every restart made this a
day-one requirement, so it was extracted, expanded into a versioned schema + crash-safe store, and inserted as
M03 (recorded in the plan as *"Moved to Now"*; the M20/M21 task still carries the note).

**Unlocked capability:** settings, graph topology, node positions and device choice are durable state, not
scratch — which is what makes long DSP tuning sessions possible.

### M04 — Real-Time Telemetry & Spectrum Streaming 🟡 *(partial — snapshot only)*

**Had to prove:** the browser can be fed live engine metrics without touching the audio thread.

**Shipped so far:** `GET /api/telemetry/snapshot` returning input/output peak & RMS dBFS, per-node execution
latency, gate state, compressor gain reduction and limiter true-peak/headroom, served entirely from the
telemetry queue.

**Not shipped:** `TelemetryStreamService` and the SSE endpoint `GET /api/telemetry/stream` (Task 4-001 is in
Plan Review; deck `docs/plans/m04_telemetry_stream_plan.html` added 2026-12-04 `f5b21ddc`), and Task 4-002 —
pointing the mockup visualizers at real packets instead of synthetic values at 30–60 FPS. The 2048-FFT RTA bin
stream is coupled to M15 and is therefore absent.

**Plan deviation:** originally this content lived inside M07 ("Live VU / Peak Meters & Per-Step Latency Bar" in
the Dear PyGui dock). The web pivot split "measure" (M07, done) from "push" (M04, pending), so the same
capability is now delivered in two steps with an SSE protocol in between.

**Unlocked capability today:** on-demand metering accurate enough for tuning. **Unlocked when M04 completes:**
smooth push-driven meters and, with M15, the RTA canvas.

### M05 — Hardware Audio Device Enumeration Service 🟢

**Had to prove:** real Windows devices can be discovered, characterised and selected at runtime.

**Shipped:** PortAudio/WASAPI input+output enumeration, sample-rate probing (48 / 44.1 / 16 kHz) and bit-depth
reporting, default-device selection, `GET /api/devices` (later extended with `playback_outputs` for AEC
reference selection) and `POST /api/devices/refresh`, wiring the results into the mockup's `#cfg-mic` and
output selectors.

**Verified by:** mocked device-list filtering, default selection, `/api/devices` JSON-schema tests; **TC7**
live device discovery + buffer switching (real-hardware dropdown confirmation still listed as pending).

**Plan deviation:** original M05 bundled *"Bundled Virtual Audio Cable Auto-Detection & One-Click Silent
Installer"* (`installer/setup_virtual_cable.py`, `VBCABLE_Setup_x64.exe -i -h`, UAC elevation, exit-code 0/3010
handling) into the same milestone. That installer was deferred to **M21-002**; the plan now explicitly records
the deferral on the M05 task line. Consequence for testers today: output goes to the browser monitor and the
A/B recorder, **not** to a virtual cable that Discord/OBS can consume.

### M06 — Lock-Free SPSC Ring Buffers, Resampler & In-Browser Monitor 🟢

**Had to prove:** the real-time boundary can be crossed without locks, allocation or drift.

**Shipped:**
- Pre-allocated `float32` circular ring with non-blocking `write()` / `read_into()` and overrun/underrun counters.
- `StreamingResampler` + format adapter: `int16`/`int24` → `float32`, 16 kHz / 44.1 kHz ↔ 48 kHz with filter state continuous across chunk boundaries (identity fast path when rates match).
- `AudioEngineService` (`src/audio/engine.py`) — mic callback → input ring → DSP worker → output ring, with `BrowserAudioStreamService` (`GET /api/audio/monitor/stream`, f32le PCM chunks) played inside the page by `BrowserAudioMonitorPlayer`, auto-suppressed while recording, and `PUT /api/global` binding device, monitoring toggle and buffer size (`64`/`128`/`256`) to a clean live stream reconfigure with rollback on failure.

**Verified by:** wrap-around / full / empty stress tests, multithreaded producer-consumer, sine continuity across
chunks, `NaN`/`Inf` absence, mock stream start/stop/restart lifecycle, recording-mute interlock; **TC8** live
in-browser monitoring.

**Plan deviation:** original M06-003 ended at *"Virtual Output & Monitor Headphones"* (engine → OS output
device). As-built, the monitor path runs through the browser via Web Audio instead, because that is the only
GUI that exists in the POC — which in turn made the 60–110 ms monitor round-trip a real DSP constraint
(documented under `KD-002`).

### M07 — Live Telemetry Collector & Meter Integration 🟢

**Had to prove:** per-node cost can be measured in nanoseconds without perturbing the pipeline.

**Shipped:** `TelemetryCollectorService` (`src/visualizer/telemetry.py`) — `time.perf_counter_ns()` per node,
total pipeline time, buffer-deadline headroom, input/output peak & RMS dBFS with ballistic decay, published
through a non-blocking drop-oldest SPSC telemetry queue to `/api/telemetry/snapshot` and the node popups.

**Verified by:** timing-accuracy, dBFS ballistics and drop-oldest tests; live meters and latency readouts
observed on hardware in TC3/TC12.

**Plan deviation:** original M07-002 specified a 60 FPS native meter dock and a top-toolbar latency bar
(`Input → … → Output | Total: X.XX ms / Budget: Y.YY ms`). Same information now renders in the browser; the
"budget vs actual" deadline framing survived as headroom telemetry rather than a toolbar string.

### M08 — Topological DAG, Solo Audition & Dual-Track A/B Recorder 🟢

**Had to prove:** the pipeline order is user data, not code — and users can hear exactly one node in isolation.

**Shipped:**
- `AudioGraphService` (`src/dsp_graph/`) — nodes + directed edges synced from the canvas, cycle detection, Kahn topological sort, disconnected-branch handling, live re-sort on `PUT /api/graph/edges`.
- `AudioPipelineService` audition matrix — click `input` → raw mic; click `output` → full graph; click one effect → raw input through only that node; shift-click several → raw input through the selection in topological order; every transition through a 5 ms cosine crossfade with the Master buffer left intact.
- `DualTrackRecorderService` (`src/audio/recorder.py`) — dual lock-free rings, non-RT WAV writer, sample-aligned
  `<id>_raw.wav` + `<id>_processed.wav` + `<id>_meta.json` parameter/audition manifest, monitor auto-mute while
  recording, REST `POST /api/recordings/start|stop`, `GET /api/recordings`, `GET /api/recordings/<id>/audio/<track>`,
  `DELETE /api/recordings/<id>`, and `/review.html` (`review.js`) with synchronized waveforms, gain-ramped instant
  A/B toggle and peak/RMS deltas. Path traversal rejected on recording IDs.

**Verified by:** linear/rewired sort, cycle rejection, all four selection states executing the exact expected
node list, click-free crossfade, exact sample-count alignment, dB-delta accuracy, monitor-mute interlock;
**TC9** live DAG rewiring, **TC10** A/B capture and review.

**Plan deviation:** original M08 was only DAG + audition. The **dual-track A/B recorder and the side-by-side
review page did not exist in the 20-milestone plan at all** — they were added here because audition tells you
what a filter *sounds* like, but not what it *changed*, and the whole POC exists to judge that difference.

### Phase 3 foundation — Task 9-000: Implemented-Only Testing Environment 🟢

**Had to prove:** the app can be tested honestly while 5 of its planned nodes are still stubs.

**Shipped:** `--test-env` / `--implemented-only` (`src/config/environment.py`) — a locked workstation mode that
exposes only implemented nodes and their allowed edges/presets, isolates recordings under `test_env/`, plus
`AuditionShadowPool` so solo-auditioning a stateful filter cannot corrupt the live pipeline's adaptive state,
strict parameter validation with non-persisting `"preview": true` slider dragging and Cancel rollback, inline
`⏺ Rec Solo A/B` inside node popups, and live gate/comp/limiter telemetry in popups.

**Verified by:** environment node/edge/preset locking, path isolation, shadow-pool state isolation, preview
non-persistence, 400-rollback tests; **TC11**.

**Plan deviation:** absent from the original plan entirely. It is a direct consequence of building the app
milestone-by-milestone: the POC needs a mode where "not implemented yet" is visible and non-destructive.

### M09 — Mic Input, Virtual Output & Optional Speaker AEC / Dereverb 🟢 *(entirely new scope)*

**Had to prove:** the app can clean a real voice in a real room with speakers playing, in Python, in real time.

**Shipped:**
- Shared primitives in `src/dsp_math/`: `DspUnitConverter`, `DspValueValidator`, `ParameterSmoother`, `CircularDelayLine`, `DcBlockerFilter`, `StftFrameProcessor`, `BiquadSosCascade`, `AudioHopFramer` (arbitrary engine block → fixed analysis hop).
- `MicInputNode` — 5 Hz `float64` DC blocker, zipper-free smoothed ±24 dB `trim`, 180° polarity invert, atomic in-place `sync_from()`.
- `VirtualOutputNode` — smoothed master gain, `outputCap` brickwall safety guard, Clip/Cap LED telemetry.
- `src/audio/loopback.py` — pure-`ctypes` Windows Core Audio loopback enumerator + stream capture with ITU 6/8-channel mono downmix, `LoopbackReferenceService` with consumer-side drift regulation and non-blocking silent fallback, thread-safe `update_sample_rate()`, single-pop reference injection into the Master buffer and every shadow clone, `IReferenceAwareNode` contract.
- `EchoCancellationNode` (`src/dsp_nodes/aec/`) — GCC-PHAT bulk-delay estimation, 256 ms Geigel + Stage-2 coherence double-talk detector, dual-filter shadow/foreground partitioned-block-frequency adaptive **PBFDAF** canceller (32–256 ms tail) with a per-frame orthogonal **non-amplifying guard** ($E_{out} \le E_{mic}$), 3-bin + temporally smoothed Wiener spectral post-filter (RES) and voice-safe room dereverb.
- GUI/API — optional `aec` in `+ Add Filter` with auto-splice/unbridge, Basic *"Cancel Speakers Feedback Loop"* macro (with atomic 0 % override parity), full Advanced grid, live ERLE/delay/loopback/DTD diagnostics, `AecEchoTestBurstPlayer`, `POST /api/audio/loopback`, `playback_outputs`, continuous 48 kHz `MonitorRingProcessor` `AudioWorklet` monitor, per-node headphones toggle.

**Verified by:** silent non-blocking read, multi-channel/7.1 mixdown, drift slip, synthetic-RIR **ERLE ≥ 20 dB**,
DTD protection under louder speaker and self-loopback, arbitrary 44.1 kHz 139/140 and 64-sample block continuity,
dereverb attenuation, divergence guard; **TC12** (I/O conditioning, `outputCap`, clip LED) and **TC13**
(loopback capture, delay lock, live speaker cancellation) verified on hardware. `127 / 127` at close.

**Plan deviation:** the largest one. **The original 20-milestone plan contains no echo cancellation, no speaker
loopback, no dereverb, no Mic Input / Virtual Output conditioning milestone** — searching it for
`echo|loopback|dereverb` returns nothing. Open-speaker monitoring is the product promise, so it became M09 and
pushed everything else right. This single milestone also produced `KD-001`/`KD-002`, which in turn produced
M11.1 and M11.2.

### M10 — High-Pass Filter Node 🔴 *(planned; not implemented at this tag)*

**Had to prove:** the cheapest perceptual win against rumble and plosives, without muddying the low mids.

**Planned scope** (deck `docs/plans/phase3_plan.html#m10-highpass`, gated at Plan Review):
`src/dsp_nodes/highpass/node.py` — Butterworth biquad cascade, `cutoff` 20–300 Hz, `slope` 6 / 12 / 18 /
24 dB/oct, `qFactor` 0.5–2.0, pre-allocated state, `PUT /api/nodes/hpf`, presets `close` / `far` /
`heavy_desk`, `-3 dB` accuracy at $f_c$, per-slope sub-bass attenuation, impulse stability, zero `NaN`/`Inf`,
plus live solo-audition sweeping in the popup.

**Current behaviour:** the `hpf` catalog row exists but is `PassthroughAudioNode`, so the node is visible in the
graph and does nothing to the signal.

**Plan deviation:** originally **M09** and the *first* DSP node built, with only 12/24 dB/oct and a 20–300 Hz
slider in a native inspector tab. It was demoted twice: reordered behind the gate because `KD-001` idle-noise
feedback was the live pain, and its slope set widened to 4 (6/12/18/24) when the research gate was applied.

### M11 — Noise Gate Node 🟢 *(with M11.1 and M11.2 hardening)*

**Had to prove:** silence the room without eating the voice, and do it while echo cancellation depends on what
the gate sees.

**Shipped (M11, `828fc55f`):** `src/dsp_nodes/gate/` — Basic mode (`thresh`, `floor`, 6.0 dB auto-hysteresis,
RMS detection) and Advanced 5-state machine (`CLOSED → ATTACK → OPEN → HOLD → RELEASE`, `closeThresh`,
`attack`, `hold`, `release`, RMS/Peak `detectMode`), `PUT /api/nodes/gate`, live gate-state + dual-threshold
envelope streaming into the popup bar, generalized remove-bridge / rank-ordered re-add splice, Schema **V1 → V2**
migration, lazy loopback arming, and upstream-gate weight preservation inside the canceller.

**Shipped (M11.1, `8b874d52`):** `GateSidechainFilter` (4th-order 250 Hz HPF + 2nd-order 4.5 kHz LPF), 15 ms RMS
smoothing, `AmbientNoiseFloorTracker` with `12 × 200 ms` stationarity-gated Min-Stats anti-latch margin,
non-blocking P95 room calibration through `POST /api/nodes/gate/calibrate`, Valin (2007) continuous per-bin
error-normalized NLMS step replacing the binary shadow freeze, WebRTC-AEC3-style subtractive RES upgrade,
Cohen & Berdugo (2002) MCRA stationary-noise-transparent dereverb, DTD-gated narrowband howl suppressor,
active-tail GCC-PHAT lock hysteresis, **Schema V3 reversing the chain to `input → aec → gate → … → output`**,
monitor-ring tightening (512 → 256 HTTP frames, 2 ms poll; Worklet 1536/6144/2048 → 768/3072/1024),
`keepAecOnMonitor` solo-audition guard, and honest AEC/gate UI. `163 / 163`.

**Shipped (M11.2):** Step 1 (`34eaa223`, **live-verified at `-6.0 dB` trim**) — event-driven WASAPI capture +
Silent Render Keeper + Adriaensen QPC DLL/PI clock controller + Smith-Gossett ASRC, lifting clean open-speaker
echo handling from `-8.0 dB` to `-6.0 dB`. Steps 2–4 (`ab54b088`, automated-verified, live `0.0 dB` check open) —
`DelayLockSupervisor` adaptive re-unlock under continuous double-talk, 5-criteria DTD-independent emergency howl
override with render-envelope RES fallback, `KD-003` shadow reset, set-based Schema V3 topology matching, DIP-clean
per-node `peak_dbfs`/`rms_dbfs`.

**Verified by:** silence muting, speech opening, anti-chatter hysteresis, exact hold-sample duration, attack/release
ballistics, plus the API/contract suites; **TC14 is authored and ready but the live gate run is still pending**.

**Plan deviation:** originally **M12**, and originally planned with the gate **upstream** of the AEC
(`input → gate → aec`). Both the ordering and the position in the roadmap were inverted after field testing:
a gate ahead of a canceller non-linearly modulates the very echo the canceller must model. The gate also gained
an entire calibration subsystem (sidechain band, ambient-floor tracker, HTTP calibration endpoint) that the
original Basic/Advanced task never contemplated.

### M12 — Dynamic Range Compressor & Peak Limiter 🟢

**Had to prove:** one milestone can both lift whispers and clamp screams without introducing artifacts, and the
app can stay stable while a human drags those controls live.

**Shipped (Task 12-000, `fa0dcdf9`):** `src/dsp_math/` dynamics primitives — `db_to_linear_into`,
`SlidingWindowMin` (van Herk-Gil-Werman `minimum_filter1d` fast path + Lemire O(1) monotonic deque),
`CascadedBoxSmoother` (drift-free `int64` `1 << 32` + vectorized `cumsum`, K=3 box FIR), `TruePeakOversampler`
(unmodified normative **ITU-R BS.1770-4/5** Table 3 48-tap 4-phase polyphase FIR, aligned `|x[n-6]|` impulse
guard, 6-sample alignment), `KWeightingLoudnessMeter` (BS.1770-4 / Brecht De Man bilinear 2-stage K-weighting at
arbitrary rates, 400 ms momentary LUFS), and the reserved `SafetyLimiter` (`src/dsp_output_controls/`) —
Signalsmith-style 4-stage zero-overshoot brickwall with slow-charging dual-stage PDR and no hard clipping.
`317 / 317`.

**Shipped (Task 12-001, `af115d6b`):** `src/dsp_nodes/compressor/` one-class-per-file package —
`CompressorNode`, `SoftKneeGainComputer` ($C^1$ quadratic knee), `CompressorBallisticsSmoother`,
`CompressorSidechainFilter` (100 Hz 2nd-order Butterworth), `CompressorLevelDetector` (10 ms causal `lfilter`
RMS/peak downward + 28 ms three-zone upward), `CompressorMacroMapper` ("Boost Whispers" / "Limit Yells" with
target-volume pills), `EffectiveCompressorProfile`, `CompressorPresetCatalog` (6 presets, `balanced` default),
allow-listed `keys.py`/`modes.py`, guarded CLI `__init__.py`; `-60…-50 dBFS` raised-cosine silence taper,
`80/10 ms` Basic-mode safety ballistics, momentary LUFS telemetry. `325 / 325`.

**Shipped (Task 12-002, `d3fa0275`):** `src/dsp_nodes/limiter/` — `PeakLimiterNode` composing `SafetyLimiter` +
`HeadroomMeter`, `-12…0 dBTP` ceilings (`-1.0` default), 5 calibrated presets (`gamer_scream`,
`opus_discord_safe`, `headphone_safe`, `broadcast_master`, `loud_max`), batch-safe preset timing, true-peak +
headroom telemetry. `330 / 330`.

**Shipped (Task 12-002B, `da6b92af`/`596b0506`/`62199c6a`/`f4fb30c6`/`39b280b3`/`f2910345`):** catalog unlock of
`comp` + `limiter`, **Schema V3 → V4** migration to `input → aec → gate → comp → limiter → output` (idempotent,
untouched-legacy param refresh, V3 backup kept), `LayoutRules` + `COMP_NAMES`/`LIMITER_NAMES` allow-lists,
the single-writer `INodeCommandExecutor` family, per-block worker exception guard, fault containment + circuit
breaker + `dsp_health`, the mockup UI sync (6 comp / 5 limiter preset mirrors, quadratic `resolve_basic()` port,
`-12…0` ceiling sliders, `-3.0/-1.5/-1.0/-0.3` chips, the previously missing `holdMs`/`autoRelease`/`detectMode`/
`rmsWindowMs`/`sidechainHpfHz` controls, live LUFS/true-peak/headroom readouts, `DspHealthPresenter` top-bar pill
with `AUTO-BYPASS`/`FAULT`/`RECOVERED` badges), 36 appended golden arrays, CLI-chain ↔ in-process equivalence,
`tests/test_api/test_m12_comp_and_limiter_api.py`, the V4-chain smoke test, and `GeometryFadeSequencer`
(`KD-005`). **`470 / 470`, live-verified by the user on `--test-env` on 2026-12-04.**

**Verified by:** `SlidingWindowMin` brute-force parity, 1M-sample zero-drift smoother, 12 kHz $45°$ $f_s/4$ ISP
capture + single-impulse guard, multi-rate 997 Hz K-weighting calibration, zero-overshoot and block-split
invariance, $C^1$ knee slope continuity and $W{=}0$/$R{=}1$ guards, §7.6 monotonicity across `-70…+6 dBFS`
(fixing a whisper inversion), zero-crossing THD suppression on 150 Hz tones, 40 Hz sidechain rejection,
charge-form slow PDR vs 3 ms click decay, lookahead alignment, independent 4× BS.1770 probe proving +12 dBFS
bursts never exceed the ceiling with zero hard clipping, transparent −12 dBFS passband, fast-vs-smooth + PDR
recovery, preset batch parity, offline CLI WAV round-trips; live TC16 popup pass.

**Plan deviation:** the original plan had these as **two separate milestones (M10 Limiter, M11 Compressor)** with
"lookahead 1–3 ms, ceiling −0.5 dBFS" and "Basic threshold/ratio/attack/release/makeup + Advanced soft knee +
lookahead". As built they are one milestone sharing a primitives layer; the limiter is a true-**peak** (BS.1770
oversampled) limiter with `-12…0 dBTP` ceilings and presets rather than a dBFS ceiling; the compressor gained an
entire **upward-compression / vocal-leveling** half that the original never had; and the milestone became the
vehicle for the concurrency and resilience architecture (executor, breaker, health, geometry fade) that no
original milestone described.

### M13 — Voice Activity Detection & Multi-Client API Hook Node 🔴 *(planned; not implemented)*

**Had to prove:** the app can tell the outside world *when someone is speaking* without altering the audio.

**Planned scope** (research dossier `docs/dsp_research/voice_activity_hook.md` + deck
`docs/plans/phase3_plan.html#m13-vad-hook`, gated at Plan Review): `VoiceActivityHookNode` (`vad_hook`,
`IVoiceActivitySource`) as a **unity-gain pass-through** combining speech-band (300–3400 Hz) adaptive SNR,
speech-band energy ratio, 512-FFT spectral flatness and zero-crossing rate into a 4-state PTT-safe FSM
(`SILENT → ONSET_DEBOUNCE → ACTIVE → HANGOVER`, with `onsetMs` click rejection, `minHoldMs`, `hangoverMs`),
fan-out through `VadHookBroadcasterService` to multi-client SSE `GET /api/hooks/vad/stream` (`TCP_NODELAY`,
periodic `vad_heartbeat`, fail-safe `active: false` on bypass/stop), `GET /api/hooks/vad/status`,
`POST /api/hooks/vad/test`, plus the mockup node and panel.

**Planned acceptance:** bit-exact audio pass-through, 12 ms keyboard-click rejection, speech onset/hangover
timing, broadband-noise flatness rejection, multi-client SSE fan-out, slow-client drop-oldest isolation,
fail-safe `active: false`, shadow-clone broadcast suppression. Manual check: `curl -N` the stream and trigger
external Push-to-Talk cleanly.

**Plan deviation:** **absent from the original 20-milestone plan entirely.** It is a new Phase 3 exit criterion:
without it the app is an audio processor with no way for Discord/OBS/a script to learn *when* someone talks,
and without the SSE fan-out pattern it forces external integrations to poll.

### 1.14 Cross-cutting: the S0–S4 DSP library-set refactor 🟢

Not a milestone in either plan, but it changed what "implemented" means. On `refactor/dsp-library-set`
(`0615e98a`, closed out `e93b0e7b`): **S0** golden vectors (`tests/golden/`) recorded *before* touching code;
**S1/S1.1/S1.2** `DspConstants`, one package per node under `src/dsp_nodes/<node>/`, the `src/dsp_cli/` runner;
**S2** the `dsp_math` library (LevelMeter, OnePoleSmoother, FftEngine, WindowFactory, BiquadDesigner,
SubWindowMinimum, primitives, resampler); **S3** `src/dsp_core/` contracts + `ICalibratable` / `ILoopbackConsumer`
/ `IReferenceAwareNode` + `NodeRegistry`/`DefaultNodeCatalog` + `GraphEdgeParser` + the architecture dependency
guard; **S4** `src/dsp_output_controls/`, `src/dsp_graph/`, AEC and gate one-class-per-file trees, a single
epsilon policy, `ScratchBuffer`, clone helper. **S5/S6 (the Rust-FFI stages) were deliberately dropped.**
The whole track was done with the 48 original golden arrays byte-identical, and they are still byte-identical
today — which is the strongest available evidence that the Phase 3 DSP behaviour is not an accident of the
refactor.

### 1.15 Pulled forward from M21 — Task 21-001A: Manual Settings Export / Import 🟢

**Had to prove:** that the settings stack M03 built is not a private format. A hand-tuned `--test-env` chain had
no way onto another machine except re-tuning it by hand, and the one writable surface — `PUT /api/settings` — is
strictly all-or-nothing and carries desktop window state with it.

**Shipped** (`aaa5c611`, 2026-12-04) — four host-layer modules, two routes, and the GUI to drive them:
- `src/config/export_service.py` — `SettingsExportService` (stateless), `SettingsExportSections`,
  `SettingsExportConstants`: a stamped, **audio-only** projection of `UserSettingsDocument.to_dict()`
  (`global` / `nodes` / `graph.active_nodes+edges` / `layout.node_positions`), with `ui`, `graph.audition` and
  `saved_at_iso` never emitted and the filename (`resonantaudio-settings-v4-YYYYMMDD.json`) generated server-side.
- `src/config/import_report.py` — `ImportAction` (applied · clamped · rejected · skipped), `SettingsImportEntry`,
  `SettingsImportReport` (bounded to `MAX_REPORT_ENTRIES = 200` but still *counting* what it dropped),
  `ReportValueFormatter`, `ImportReportConstants` / `ImportReportJsonKeys`. Pure vocabulary; no merge logic.
- `src/config/import_domains.py` — `ImportFieldDomain`, `ImportFieldKind`, `SettingsValueDomainConstants`,
  `SettingsValueDomainResolver`: every bound **names** the constant that already owns it
  (`GateConstants.MIN_THRESH_DB`, `BufferSizePreset`, `DspBaseConstants.MIN_SAMPLE_RATE`,
  `LevelStageConstants.MIN_CAP_DB` …), following the precedent `LimiterConstants.MIN_CEILING_DB` already set.
  Passthrough stub nodes (`denoise`, `hpf`, `eq`, `anc_input`, `anc_filter`) publish no validation schema, so their
  params get **type-only** domains derived from the factory default — wrong types still refused, no range claimed
  that nobody published.
- `src/config/import_service.py` — `TolerantSettingsLoader` + `SettingsImportService` + `SettingsImportConstants` +
  `ImportClassification`: migrate (`SettingsSchemaMigrator`) → deep-merge onto the **current** document → clamp or
  reject per field → report → apply → persist. The single whole-file refusal is a `schema_version` newer than 4.
- `GET /api/settings/export` (200: `document` + `filename` + `download_headers` + `sections` + `schema_version`)
  and `POST /api/settings/import` (200: `report` + `live_applied` + `persisted` + `settings` + `settings_status` +
  `hydration`; 400 only for the future-version refusal; 500 **with the report in `data`** when the worker refuses,
  leaving the store revision untouched). Reuses the router's existing 1 MiB / object-root / non-finite guards.
- **GUI:** the ⚙ *Local Settings Storage* row became three buttons — **↓ Export Settings** (Blob download named by
  the server), **↑ Import Settings** (hidden `.json` file input → client size/object guards → report dialog with
  action chips, notes and rows grouped by path, then a re-render through the existing `_applyHydratedSettings()`
  + toast) and **↺ Reset Defaults**. `SettingsTransferConstants` + `SettingsImportReportPresenter` hold the
  strings and rendering; both new buttons are disabled with a tooltip when the backend is unreachable.

**Verified by:** `52` new tests — `tests/test_config/test_import_loader.py` (27: merge matrix, domain resolver, the
404-token leak guard, and a **drift guard** asserting all `84` `DEFAULT_NODE_PARAMS` keys resolve to a domain),
`tests/test_api/test_settings_transfer_api.py` (14: live-HTTP export→import→export identity, verb/path guards,
wire guards, live-rejection isolation), `tests/test_config/test_export_service.py` (11) — taking the suite to
`522 / 522`, plus the user's live `--test-env` pass recorded as `MANUAL_TESTING_PLAN.md` **TC17**.

**Plan deviation:** M21 was written as one task (`21-001 Shareable Named Preset Libraries`) that never promised raw
settings transfer at all; the deck planned **skip** for unknown keys, unknown nodes and bad types. Implementation
**rejects** those instead — so a typo can never look like a deliberate omission — and reserves *Skipped* for
recognised-but-out-of-scope content (`ui`, `graph.audition`, the export envelope keys). The planned
`import_loader.py` became three modules with one reason to change each; the planned `SettingsExportEnvelope` DTO
and `SettingsImportResult` aggregate were dropped as unnecessary indirection; and apply-then-persist is expressed
as an injected `persist_and_apply` callback owned by `SettingsController` so the config layer never imports the
repository or the DSP worker. Deferred rather than skipped: `Content-Disposition` through the router (Option B,
needs an `ApiDispatchOutcome`), and an abstract `AudioNode.get_parameter_domain()` (blocked by the frozen
`aec`/`gate` `__all__` and the one-class-per-file rule).

**Unlocked capability:** an audio setup is now a portable artifact — share it, back it up, hand-edit one number in
Notepad, and bring it back without resetting anything else. The same transfer layer is what M21's named preset
libraries will be built on.

---

## 2. Expected capability when Phase 3 is fully implemented

With M10 and M13 landed and M04 finished, the POC stops being "effects that work" and becomes the thing the
project actually set out to prove — a **complete, safe, inspectable vocal chain** you can build, audition,
measure and trigger from outside. Concretely, at Phase 3 completion a tester should be able to:

1. **Run the full intended chain** `input → aec → gate → hpf → comp → limiter → output` (V4 graph extended by an HPF edge, plus a schema bump if the default topology changes) with
   **all six** vocal nodes implemented — no passthrough placeholder left in the Phase 3 set — on real hardware
   at 48 kHz with block sizes 64/128/256.
2. **Shape a voice end to end**: remove rumble and plosives with a 20–300 Hz HPF at four slopes (6/12/18/24 dB/oct)
   and `close`/`far`/`heavy_desk` presets; cancel speaker echo and room tail; gate the room floor with a
   calibrated P95 noise profile; lift whispers and clamp screams with LUFS-referenced leveling; and hold a
   measured `-1.0 dBTP` ceiling through live parameter changes — each of these currently true except the HPF.
3. **Hear any subset instantly**: solo one node, chain a shift-selected subset in topological order, or compare
   raw-vs-processed on `/review.html` for every node in the chain — with adaptive filter state protected by
   shadow clones so auditioning cannot poison the running pipeline.
4. **Rewire everything live and safely**: drag, splice and re-order nodes while audio flows, with every mutation
   serialized onto the DSP worker, invalid batches rejected without state loss, a single bad node costing one
   block instead of the stream, and the health pill showing `AUTO-BYPASS`/`FAULT`/`RECOVERED` rather than audio
   silently stopping.
5. **Drive the app from outside the app (new at M13)**: subscribe to `GET /api/hooks/vad/stream` and let an
   external Push-to-Talk script, OBS macro or agent react to speech state with click-proof onset debounce and
   hangover, or poll `/api/hooks/vad/status` — while `vad_hook` sits in the graph changing nothing about the audio.
6. **Watch real metrics instead of simulated ones (new at M04 completion)**: SSE-push peak/RMS, per-node
   microsecond cost, gate envelope, compressor gain reduction and limiter headroom to the browser at 30–60 FPS —
   the last step before M15 can put a genuine vocal spectrum behind the EQ.
7. **Reproduce and verify offline**: run any single node, or the whole chain, on a WAV file with the per-node CLI
   and get bit-identical results to the in-process pipeline (the golden vectors plus CLI-chain parity tests
   already guarantee this for the five shipped nodes; HPF and VAD join it at implementation time).
8. **Trust the numbers**: `522+` automated tests green, golden baseline intact, Ruff + Pyrefly at zero, and a
   documented manual harness where every open hardware question is named (TC14, KD-001/KD-002 at `0.0 dB`)
   instead of assumed.
9. **Move the setup between machines (already true at this tag, not a Phase 3 completion item)**: export the
   audio setup to `resonantaudio-settings-v4-YYYYMMDD.json`, hand-edit it, import it back, and read the per-field
   report — Task 21-001A landed early (§1.15). What Phase 3 completion does *not* add is a named **preset
   library**; sharing a whole setup as one file is the half that exists.

**Explicitly still out of scope after Phase 3:** graphic EQ and RTA (Phase 4), AI denoise and dual-mic ANC
(Phase 4), multi-instance nodes, script sandbox, MCP control, named preset libraries, virtual-cable provisioning
and packaging (Phase 5). Manual settings file transfer is **not** in that list — it shipped. "Phase 3 complete"
means *a complete, live, safe vocal DSP core* — not a shippable app.

---

## 3. What the application cannot do yet

### 3.1 Inside Phase 3's own boundary
- **M10 HPF**: no cutoff/slope/Q processing; `hpf` is a visible no-op in the graph.
- **M13 VAD hook**: no `vad_hook` node, no `/api/hooks/vad/*`, no external speech-state integration.
- **M04 telemetry streaming**: poll-only snapshots; no SSE publisher, no 30–60 FPS push, and the mockup
  visualizers still fall back to synthetic values where no packet exists.
- **No physical/virtual output leg**: processed audio reaches the browser monitor and the A/B recorder; routing
  to a virtual cable that Discord/OBS can select is Phase 5 (M21-002).

### 3.2 Phase 4 (not started)
- **M14 Graphic EQ** — no biquad peaking bank, no 7/10/15/custom bands, no curve interpolation
  (Bezier/B-spline/polyline/Catmull-Rom), no axis-locked 2D band manipulation.
- **M15 RTA spectrum engine** — no 2048-FFT Hann windowed pre/post-EQ analyzer, so the project's stated
  "visual-first" flagship — a filter-interactive vocal spectrum behind the EQ faders — is mockup theatre today.
- **M16 AI denoise** — no 480-sample FIFO adapter, no room-noise profiler, no RNNoise, no DeepFilterNet, no
  hardware-tier policy (`denoise` stub). `onnxruntime` and `deepfilternet` are installed as declared dependencies
  but no node consumes them.
- **M17 Dual-mic ANC** — no `anc_input` capture, no 2-in/1-out NLMS subtraction with double-talk leak protect.

### 3.3 Phase 5 (not started — except the 21-001A settings transfer pulled forward, §1.15)
- **M18** multi-instance spawning (exactly one instance per node type today), **M19** programmable script-node
  sandbox (`UserScriptContext`, auto-generated sliders), **M20** embedded MCP server (`get_graph_topology`,
  `set_node_parameter`, …) — so no AI-agent control despite `AGENTS.md` and `src/mcp/` scaffolding.
- **M21** shareable **named preset libraries** (`/api/presets` does not exist, and `src/config/presets.py` is still
  the empty plan-level entry), VB-Audio silent installer, standalone bundle + app-mode window, finalized Rust
  blueprint. *No longer missing:* manual settings **export/import** — Task 21-001A landed 2026-12-04 (§1.15), so a
  hand-built setup can already leave the machine as a file and come back from a hand-edit. Curated, named,
  browsable preset packs are still the open half of M21-001.
- **No native window at all**: `--no-gui`/`-hl` only change logging and daemon behaviour; the app is always
  HTTP server + browser.

### 3.4 Platform & product maturity
Windows 10/11 only (WASAPI + `ctypes` loopback paths), Python 3.12, single local user, no installer, no code
signing, no updater, no crash reporting off-machine, no i18n, acknowledged placeholder name, and **Rust is
documentation only** — no Rust source, Cargo manifest, FFI or Rust CI exists by explicit project rule.

---

## 4. Original plan → as-built (decision ledger)

The 2026-11-03 plan (`5dfe4593`) was **20 milestones for a native desktop app**. The as-built plan is
**5 phases / 21 milestones around a web workbench**. The renumbering map:

| Original | As-built | Nature of change |
| :--- | :--- | :--- |
| M01 scaffolding + base interfaces | **M01** | Same intent; type gate swapped, tree later dismantled |
| M02 Dear PyGui shell + dark theme | **M02 HTTP server + mockup host** | **Replaced** — native GUI deleted |
| M03 `dpg` node graph canvas | browser canvas (GUI_SPEC §2–3) + **M08** DAG | Re-hosted in the web front-end |
| M04 settings modal + inspector dock | browser popups + **M03** settings storage | Re-hosted, plus real persistence added |
| M05 device enumeration **+ VB-cable installer** | **M05** enumeration only; installer → **M21-002** | Split and deferred |
| M06 lock-free engine + live passthrough | **M06** rings, resampler, in-browser monitor | Output leg re-targeted to the browser |
| M07 meters + latency bar (native UI) | **M07** collector + **M04** stream/poll API | Split into measure vs push |
| M08 DAG + audition | **M08** + **dual-track A/B recorder & review page** | Scope added |
| — (nothing) | **M09 Mic Input / Virtual Output / AEC + dereverb** | **New scope** |
| M09 High-Pass 12/24 dB/oct | **M10** High-Pass 6/12/18/24 dB/oct | Demoted, widened, unimplemented |
| M12 Noise Gate | **M11** (+ **M11.1**, **M11.2**) | Promoted ahead of HPF; order reversed; calibration added |
| M10 Limiter + M11 Compressor | **M12** merged comp + limiter | Merged; true-peak + upward leveling |
| — (nothing) | **M13 VAD hook + SSE** | **New scope** |
| M13/M14 RNNoise / DeepFilterNet | **M16** (merged) + **M17** ANC | Merged, deferred, ANC added |
| M15 Graphic EQ 6/10/18 | **M14** 7/10/15/custom | Renumbered, band grid changed |
| M16 RTA overlay | **M15** | Swapped with EQ |
| M17 multi-instance | **M18** | Shifted |
| M18 script sandbox | **M19** | Shifted |
| M19 MCP | **M20** | Shifted |
| M20 presets + installer + Rust | **M21** (+ settings persistence → **M03**, + settings file transfer → **21-001A**) | Split and pulled forward |

Other standing decisions:

| Area | Originally | As built |
| :--- | :--- | :--- |
| **Code layout** | Flat `src/dsp/{base,graph,pipeline,highpass,limiter,compressor,gate,denoise*,eq,resampler,custom_node}.py` | Layered libraries `dsp_core ← dsp_math ← dsp_output_controls ← dsp_nodes/* ← dsp_graph, dsp_cli`, enforced by `tests/architecture/` (S0–S4) |
| **Node instantiation** | `NodeFactoryService` with `POST /api/nodes/spawn` | `NodeRegistry` + one `CatalogEntry` per node; spawning deferred to M18 |
| **Thread ownership** | Control threads mutate nodes directly (implied by the original diagrams) | Single-writer `INodeCommandExecutor`; HTTP threads submit closures and wait |
| **Failure semantics** | Unspecified | Contained per-block faults, 8-failure breaker, `dsp_errors`/`dsp_health`, apply-then-persist, bounded hydration timeouts, atomic batch rollback |
| **Default pipeline** | `resample → gate → denoise → limiter → compressor → highpass → EQ` | Topology is user data; canonical chain `input → aec → gate → comp → limiter → output` via Schema V2 → V3 → V4 |
| **Design process** | Markdown specs only | Mandatory interactive 2-axis HTML plan decks with draggable UML + a **Plan review sign-off gate** + a **post-implementation plan-sync** rule + a **cited research dossier before any filter is planned** (`60602ae2`, `b4e5289e`, `858e8256`, `AGENTS.md`) |
| **Quality gates** | mypy `--strict` + Black | Ruff + Pyrefly at 0/0 across pre-commit, GitLab CI and Docker; CI pinned to Python 3.12 only (3.10 entry removed, `d82d50cf`) |
| **Testing strategy** | Per-milestone unit + smoke | Golden-vector baseline (append-only), architecture guards, GUI↔API contract tests, offline CLI parity, a dedicated `MANUAL_TESTING_PLAN.md` hardware harness, `--test-env`; plus a **drift guard** on the import domain table (`21-001A`): a new node parameter with no value domain fails the build rather than becoming an unclamped hole |
| **Rust** | Migration blueprint as a POC deliverable + Rust parity columns in every deck + refactor stages S5/S6 | **Documentation only**; writing Rust in the POC is prohibited; S5/S6 dropped |
| **Name** | *ResonantAudio* assumed | Confirmed placeholder, rebrand at the Rust migration (`c727bdc1`) |
| **Workflow** | Conventional human-authored project | Built via **agentic coding** (primarily Gemini, with occasional Claude and Qwen) under hands-on developer oversight, strict quality standards, and UML/plan-review gates; parallel agent worktrees labelled `unverified agent: worktree <id>:` until reviewed |

---

## 5. Bugs found along the way

### 5.1 Fixed

| ID | Defect | Sev | Resolution & evidence |
| :--- | :--- | :--- | :--- |
| **KD-003** | `reset_all_nodes()` defined twice; the surviving copy never reset audition shadow clones (the dead copy called a non-existent `graph.list_nodes()`) | Low | Shadow-pool reset wired in; `AudioNode.reset()` clears `peak_dbfs`/`rms_dbfs`. `tests/test_dsp_graph/test_public_api.py::TestResetAllNodes` *(M11.2 Step 4)* |
| **KD-004** | Live writes from HTTP threads raced the DSP worker: limiter `lookahead`/`holdMs`/`reactionMode` or AEC `tailMs` resizes window/partition arrays mid-block → `ValueError: could not broadcast input array`, worker dies, **engine still reports `RUNNING` with no audio** within 10–90 requests | **High** | `INodeCommandExecutor` + `WorkerCommandExecutor` (`queue.SimpleQueue`, `get_nowait`, non-blocking claim, `0.25 s` / `2.0 s` timeouts, ownership-keyed detach) + per-block worker try/except. Found by stress-probing the live API 2026-12-03. `test_live_node_updates_api.py` proves **0 lost blocks** where the inline path loses **70** |
| **KD-005** | Changing limiter timing geometry mid-stream let `+4.74 / +6.20 dBTP` through a `-1.0 dBTP` ceiling (a naive reset *also* rang the 4× true-peak filter to `-0.85`/`-0.40 dBTP`; a fade-in alone did nothing) | **High** | `GeometryFadeSequencer`: 1.0 ms fade-out → rebuild at the null → refill hold → 1.0 ms fade-in; unchanged geometry never arms a transition, so steady state is bit-identical. 60-case sweep worst case `-0.996 dBTP`; holds at 8/44.1/96/192 kHz, blocks 32–1024, back-to-back changes 0–96 samples apart (`f2910345`) |
| M12 review #5 / #8 | Rejected batches wiped live DSP state (`clear_parameters()` + `reset()`); `reactionMode` re-applied raw timing on every full-state PUT echo | High / Med | Whole-batch pre-validation with value-only rollback; `reactionMode` is a preset applied only on mode change |
| M12 review #1 / #7 | `update_edges`, `set_audition`, `calibrate_gate` and hydration steps bypassed the executor; hydration failures were swallowed | High | All writers routed through the executor; `NODE_APPLY_TIMEOUT_S = 2.0` bounds every hydration call; HTTP 500 + `nodes_applied=false`, document preserved |
| M12 review #6 | `PUT /api/global` persisted a document the engine may have refused | Med | Apply-then-persist with best-effort reconfigure revert |
| M12 review #9 | `CompressorNode.reset()` left stale telemetry; the upward detector did not track the sidechain every block → whisper lift of up to **7.1 dB** arriving 100 ms late after a toggle | Med | Super-call reset + idle meter republish + per-block sidechain tracking |
| M12 review #10 | A deterministically failing node dropped ~**950 blocks/s** while status stayed `RUNNING` | **High** | Fail-open containment, fail-safe limiter clamp, 8-failure circuit breaker, `dsp_errors`/`dsp_health` + UI badges |
| M11.1 | Gate **latch-up** on an idle room (min-stats floor latched open), non-linear gate-before-AEC behaviour, narrowband howl risk | Med | Stationarity-gated 12 × 200 ms anti-latch margin, voice-band sidechain, canonical `aec → gate` order, DTD-gated howl suppressor |
| M11.2 Step 1 | Sleep-jittered loopback polling drifted against the sound-card clock, collapsing cancellation at moderate gain | Med | Event-driven WASAPI + Silent Render Keeper + QPC DLL/PI + Smith-Gossett ASRC; live gain ceiling `-8.0 → -6.0 dB` |
| `78fbf951` | **100 % false double-talk freeze** under positive mic trim (+5 dB) and a 128-sample DTD coherence lag → runaway full-scale howl | **High** | Zero-lag gain-adaptive DTD + Stage-2 coherence test |
| `c4ca9529` | Fragile loopback lifecycle, STFT delay gating gaps, Basic-macro parity gaps after the first M09 hardware pass | Med | Loopback lifecycle hardening + delay gating + macro fixes |
| `c28e73e2` | Non-numeric gate calibration duration returned HTTP **500** instead of 400 (regression introduced by the Pyrefly cleanup) | Low | Route-boundary validation restored |
| `3fc3a3ac` | No mic selector inside the Mic Input popup; broken `/review.html` navigation; recordings did not persist which mic produced them | Low/Med | UI + recorder metadata fixes; reference vocal sample added |
| `76bce75b` | PortAudio silently negotiated a hardware rate different from the request (observed on M-Audio M-Track Solo; octave-down artifact investigated in `docs/recording_analysis_20261204.md`), and the calibration feed outran the input ring | Med | Hard-fail on real stream-rate deviation (`PaStreamInfo.sampleRate`), observed-delivered-block-size diagnostics (`get_negotiated_input_block_size()`), paced calibration feed |
| Toolchain | Ruff `E501`/lint debt, Pyrefly type errors and unused ignores, GitLab Linux runners mis-analysing Windows paths, 3.10 matrix noise | Low | Full cleanup to **0/0**; `python-platform` pinned to `win32`; 3.12-only CI |

### 5.2 Not fixed yet

| ID | Issue | Status | Tester guidance |
| :--- | :--- | :--- | :--- |
| **KD-001** | Ambient room noise self-oscillates over open speakers above the stable input-gain ceiling. Progress is benchmarked as max usable `trim`: `-8 dB` (M09) → **`-6 dB` live-verified** (M11.2 Step 1) → `0 dB` implemented, **live check open** → `+10 dB` stretch | `In Progress` · Med | Keep `trim ≤ -6.0 dB` on speakers; headphones otherwise |
| **KD-002** | Live monitor + open speakers feeds the *cleaned* voice back into the mic (continuous double-talk after a ~60–110 ms browser round-trip). Monitoring is muted during A/B recording, so monitor and recording genuinely sound different | `In Progress` · Med | Headphones, or Monitor OFF + `⏺ Rec Solo A/B`; keep popups closed so audition stays on Master Output |
| **KD-004 residual** | Not yet audited for the same race: `AudioEngineService.reconfigure`, `update_sample_rate`, `consume_calibration_result`, loopback arming (`_sync_aec_loopback`); reads (`get_node`, telemetry) still execute on HTTP threads | Open follow-up | Avoid hot-swapping device/sample rate *while* audio flows |
| Batch atomicity residual | `gate` and `aec` do not pre-validate batches, so a rejected batch briefly applies earlier keys before the value-only restore | Open follow-up | Send complete valid batches; expect a brief transient, never state loss |
| Limiter preset residual | A `reactionMode` change whose derived timing equals the current timing is treated as a full-state echo | Minor | — |
| Review-process residual | The 2026-12-04 mockup UI sync (`f4fb30c6`) and test deliverables (`39b280b3`) cleared every mechanical gate but have not had their own line-by-line review pass | Process | — |
| **Pending manual verification** | TC14 (live gate), TC15 (offline runner sweep), KD-001/KD-002 speaker re-test at `0.0 dB`, M03 restart persistence, M05 real device dropdown, M11.2 `0 dB`/`+10 dB`, `comp`/`limiter` Raw-vs-Filtered A/B on `/review.html`, `Scream Blocked` badge vs live peaks, `KD-005` geometry-change-under-flowing-audio re-test | Open | These are the RC's priority test list |
| **Doc drift** | `ARCHITECTURE.md` §2 still states the mockup "does not render `dsp_health` yet (Part B pending)"; Part B shipped in `f4fb30c6` and `GUI_SPECIFICATION.md` §5.5 records it as shipped | Trivial | Cosmetic; fix on the next doc-sync pass |
| Unmeasured | No end-to-end CPU/latency budget figure published for the full V4 chain on a low-tier machine (per-node ns telemetry exists; the aggregate hardware-tier policy belongs to M16) | Open | Report observed deadline headroom when testing |

---

## 6. How to test this build

```bash
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt

# Live workbench (must use the project venv — system Python has no numpy)
.venv\Scripts\python.exe main.py -w 8765 -hl --test-env     # → http://localhost:8765

# Gates
.venv\Scripts\pytest.exe -q                 # 522
.venv\Scripts\pytest.exe -m smoke -q        # 19
.venv\Scripts\pytest.exe -m integration -q  # 4
.venv\Scripts\ruff.exe check . && .venv\Scripts\pyrefly.exe check --enabled-ignores pyre

# Offline, no audio device required
.venv\Scripts\python.exe src/dsp_nodes/limiter/__init__.py -i in.wav -o out.wav -p limiter_settings.json
.venv\Scripts\python.exe src/dsp_nodes/aec/__init__.py -i in.wav -o out_aec.wav -p aec.json -r loopback.wav
```

`MANUAL_TESTING_PLAN.md` order of attack for a fresh tester: TC3 (server + render) → TC5 (security) →
TC7 (devices/buffers) → TC8 (monitor) → TC9 (rewire) → TC12/TC13 (conditioning, AEC) → TC16 (comp/limiter,
presets, `dsp_health`) → TC17 (settings export → hand-edit → tolerant import report) → then the open items:
**TC14**, the `0.0 dB` speaker re-test, and the `comp`/`limiter` A/B capture on `/review.html`.

---

## 7. Release identity notes

- `pyproject.toml` declares `0.1.0`; a PEP 440-valid tag would be `v0.1.0rc1`. The human label
  ("POC - 0.1.0-RC - PRE-ALPHA") can live in the release title either way.
- **Phase 3 is functionally but not literally complete**: M10 and M13 sit in Plan Review with no code. Tagging
  now captures a verified, live-tested baseline; if the tag must mean "Phase 3 done", land M10 + M13 (and
  ideally M04), promote their rows in §1 and §2, drop them from §3.1, and bump the settings schema if the
  graph changes.
- This baseline was first written before Task 21-001A landed; it now points at `aaa5c611`, which additionally
  carries Task 21-001A (deck `743d163f` → `aaa5c611` *feat: add settings export/import with tolerant partial
  loading*, pushed to `origin`) and the M12 `Part 3b` / `KD-005` fix (`f2910345`). `main` was linearised when
  21-001A landed, so the earlier merge commits are not part of its history. Test counts, the §1 capability
  rows and §3 were re-observed on `aaa5c611` (`522 / 522`, `98` commits since `5dfe4593`).
