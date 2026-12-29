"""Names, folders and texts of the frontend builder."""


class BuilderConstants:
    """Paths are relative to the checkout, with forward slashes."""

    FRONTEND_DIR: str = "frontend"
    MODULES_DIR: str = "frontend/node_modules"
    LOCK_FILE: str = "frontend/package-lock.json"
    NODE_VERSION_FILE: str = "frontend/webapp/package.json"  # its "engines" name the version
    WORK_DIR: str = "frontend/.build"  # new builds until they are finished, old ones while swapped
    BUILD_LOCK_FILE: str = ".run/frontend-build.lock"
    STAMP_FILE: str = "build-stamp.json"
    PACKAGES_MARKER: str = ".simply-voice-packages"  # inside node_modules, so it goes with them
    VITE_SCRIPT: str = "frontend/node_modules/vite/bin/vite.js"
    INDEX_FILE: str = "index.html"

    # What every build reads besides its own folder
    SHARED_SOURCES: tuple[str, ...] = (
        "frontend/package.json",
        LOCK_FILE,
        "frontend/tsconfig.base.json",
        "frontend/shared",
    )
    SKIPPED_FOLDERS: frozenset[str] = frozenset(
        {"node_modules", "dist", "tests", "__pycache__", "cfg"}
    )
    # Files an editor or the system leaves behind; the generated deck data is made from the rest
    SKIPPED_FILES: frozenset[str] = frozenset(
        {
            ".DS_Store",
            "Thumbs.db",
            "Desktop.ini",
            "uml.bundle.json",
            "modules.bundle.json",
            "metadata.json",
        }
    )
    SKIPPED_ENDINGS: tuple[str, ...] = (".swp", ".swo", "~", ".pyc")

    NPM_INSTALL_ARGUMENTS: tuple[str, ...] = ("ci", "--include=dev", "--no-audit", "--no-fund")
    LOCK_WAIT_S: float = 900.0  # a first download on a slow line
    LOCK_POLL_S: float = 0.2
    MOVE_ATTEMPTS: int = 25  # the running app or a virus scanner may hold a file for a moment
    MOVE_PAUSE_S: float = 0.2
    SHOWN_ERROR_LINES: int = 20

    WINDOWS_INSTALL_COMMAND: str = ".\\setup.ps1 --install"
    UNIX_INSTALL_COMMAND: str = "./setup.sh --install"
    MSG_CURRENT: str = "The {label} is up to date."
    MSG_BUILDING: str = "Building the {label}..."
    MSG_BUILT: str = "Built the {label} in {seconds:.0f} s."
    MSG_WAITING: str = "Another build is running in this folder; waiting for it..."
    MSG_LOCK_TIMEOUT: str = "Another build in this folder did not end"
    MSG_OLD_KEPT: str = "Warning: the {label} could not be updated, so the earlier build is used."
    MSG_NO_BUILD: str = "The {label} could not be built, and there is no earlier build."
    MSG_NODE_MISSING: str = "Node.js {needed} or later is not installed. Get it with: {command}"
    MSG_NODE_OLD: str = (
        "Node.js {found} is too old, {needed} or later is needed. Get it with: {command}"
    )
    MSG_NPM_MISSING: str = "npm, which belongs to Node.js, is not installed. Get it with: {command}"
    MSG_INSTALLING: str = "Installing the npm packages..."
    MSG_LINKED: str = "frontend/node_modules is a link to another folder; it is used as it is."
    MSG_LINK_EMPTY: str = "frontend/node_modules is a link to a folder without the npm packages"
    MSG_COMMAND_FAILED: str = "{step} failed (exit code {code}):\n{output}"
    MSG_INCOMPLETE: str = "The new build has no {name}"
    MSG_NOT_OWNED: str = "The new build has files that BuildTarget does not name: {names}"
