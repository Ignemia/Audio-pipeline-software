# M21 Task 21-006: Setup paths and built pages out of git

Status: implemented 2026-12-29. Requirements and design approved by the user on 2026-12-29.

## Requirements (the user's words, shortened)

1. `frontend/webapp/dist` is not tracked; it is built on setup and then on startup, only when something changed. The docs deck is handled the same way.
2. Setup has three paths: Docker with a guided choice of the main microphone, the ANC microphone (or skip) and the output virtual cable; installing from the command line (winget, or the detected package manager of the system), now Python and Node.js, later perhaps CMake or Cargo; or a list of what to install by hand.
3. The user may have to agree to winget's licence, so the terminal stays open.
4. On Linux the automatic installation is run with sudo, or everything is installed by hand. No question before every command.

## Building

One tool, `tools/frontend_builder`, is called by setup, the run scripts, CI and `npm run build`. It hashes the sources and compares the result with the stamp in the last build. Vite cannot rebuild parts of a production build, so a change builds the page again, which takes a few seconds. Classes: `ARCHITECTURE.md`, "Built pages".

- Start: the web interface is checked before the app starts, the deck in the background once the app answers.
- Node.js missing or too old: the earlier build is used with a warning; without one the start stops and names the setup command.
- No version file is kept by hand. The needed Node.js version stands in `frontend/webapp/package.json`; a test compares the copies in the setup scripts.

## Setup paths

- **Menu** only in a terminal, only when something is missing and no path was chosen. `CI`, pipes and files count as no terminal.
- **Windows**: winget runs with its output untouched, so its questions are visible. Afterwards the folders of the new PATH are added to the running one.
- **Linux**: `PACKAGE_TABLE` in `setup_parts/setup_paths.sh` lists packages per manager and tool. The version is asked first, and only one that fits is installed. A new tool is a set of rows, a name and a check. After the packages, setup starts itself again as the user who called sudo.
- **Docker on Linux**: the container uses the PulseAudio socket of the desktop, which PipeWire offers too. `/dev/snd` was rejected: its devices belong to one program at a time, and a virtual cable does not appear there. The image is built with the user's number, because PulseAudio answers only its own user. `docker-compose.override.yml` holds the choice, the entrypoint gives the devices fixed names, and `docker/store_devices.py` writes these into the settings.
- **Docker elsewhere**: no direct way to the sound devices, so the limits are explained and the installation is recommended. The same holds for Docker Desktop and rootless Docker on Linux.

## Decisions

- D1: winget runs without `--accept-package-agreements`; the user answers.
- D2: No third-party package source is ever added.
- D3: The ANC microphone can be chosen and gets a name in the container, but the app has no use for it yet.
- D4: The container does not start with the computer, because the sound server runs only while the user is logged in.
