#!/bin/sh
# Stop the ResonantAudio server started by run.sh (or by hand from this folder).
# Same as: ./run.sh stop  (SIGINT for a clean shutdown, then SIGTERM/SIGKILL)

exec "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/run.sh" stop
