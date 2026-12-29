"""Session-wide pytest fixtures: keep test runs off the repository files and the speakers."""

import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from src.audio import RecorderConstants
from src.audio.loopback_reference_service import loopback_reference_service
from src.common import RepositoryRoot
from src.config import StorageConstants
from src.diagnostics import DiagnosticsConstants, RuntimeLog
from src.dsp_inference import (
    GpuAdapterProbe,
    ModelAssetCatalog,
    ModelAssetLocator,
    NpuProbe,
)
from src.hardware.hardware_fact_reader import hardware_fact_reader
from src.win32 import ComputerFacts, ProcessPriorityClass
from tests.support.mock_loopback_factory import MockLoopbackFactory
from tests.support.node_fault_watch import NodeFaultWatch
from tests.support.real_file_guard import RealFileGuard


@pytest.fixture(scope="session", autouse=True)
def Isolate_Debug_Directory(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    """Point SIMPLY_VOICE_DEBUG_DIR at a temporary directory for the whole test session."""
    previous = os.environ.get(DiagnosticsConstants.ENV_DEBUG_DIR)
    try:
        debug_dir = tmp_path_factory.mktemp("debug_probes")
        os.environ[DiagnosticsConstants.ENV_DEBUG_DIR] = str(debug_dir)
        yield debug_dir
    except Exception:
        raise
    finally:
        if previous is None:
            os.environ.pop(DiagnosticsConstants.ENV_DEBUG_DIR, None)
        else:
            os.environ[DiagnosticsConstants.ENV_DEBUG_DIR] = previous


@pytest.fixture(scope="session", autouse=True)
def Keep_Test_Priority() -> Iterator[None]:
    """No test may put its process before the programs that somebody uses on this computer."""

    def refuse(*_arguments: int) -> bool:
        """Answer as a system that does not allow it."""
        try:
            raise PermissionError("tests keep the priority they were started with")
        except Exception:
            raise
        finally:
            pass

    patch = pytest.MonkeyPatch()
    try:
        patch.setattr(ProcessPriorityClass, "s_Set", staticmethod(lambda _class: False))
        patch.setattr(os, "setpriority", refuse, raising=False)
        yield
    except Exception:
        raise
    finally:
        patch.undo()


@pytest.fixture(scope="session", autouse=True)
def Open_No_Console_Windows() -> Iterator[None]:
    """A program that a test starts gets no console window, which could take the focus.

    Windows opens one for every console program when the tests themselves run without a console.
    What such a program starts in turn shares its hidden console.
    """
    patch = pytest.MonkeyPatch()
    real_start = subprocess.Popen.__init__
    no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # 0 outside Windows

    def start_hidden(process: subprocess.Popen[Any], *arguments: Any, **options: Any) -> Any:
        """Start the program as asked, only without a window; None, as of every constructor."""
        try:
            options["creationflags"] = options.get("creationflags", 0) | no_window
            return real_start(process, *arguments, **options)
        except Exception:
            raise
        finally:
            pass

    try:
        patch.setattr(subprocess.Popen, "__init__", start_hidden)
        yield
    except Exception:
        raise
    finally:
        patch.undo()


@pytest.fixture(scope="session", autouse=True)
def Mute_Real_Speaker_Capture() -> Iterator[None]:
    """An app or engine that a test builds without a speaker capture gets a fake one."""
    patch = pytest.MonkeyPatch()
    try:
        patch.setattr(
            loopback_reference_service, "WasapiLoopbackStreamFactory", MockLoopbackFactory
        )
        yield
    except Exception:
        raise
    finally:
        patch.undo()


@pytest.fixture(scope="session", autouse=True)
def Refuse_Real_Sound_Devices() -> Iterator[None]:
    """An app or engine that a test builds without a stream factory opens no real microphone.

    The import of sounddevice fails as if PortAudio were missing, unless a test puts its own
    stand-in into sys.modules or hands one over.
    """
    patch = pytest.MonkeyPatch()
    try:
        patch.setitem(sys.modules, "sounddevice", None)
        yield
    except Exception:
        raise
    finally:
        patch.undo()


@pytest.fixture(scope="session", autouse=True)
def Read_No_Real_Hardware() -> Iterator[None]:
    """An app that a test starts finds a processor without a name and no cards on any computer.

    A test that wants parts scripts them; one that tests the reading itself keeps the real
    function in a class attribute, which is set before this runs, and scripts Windows.
    """
    patch = pytest.MonkeyPatch()
    try:
        patch.setattr(ComputerFacts, "s_GetMemoryMb", staticmethod(lambda: 0))
        patch.setattr(ComputerFacts, "s_GetProcessorName", staticmethod(lambda: ""))
        patch.setattr(ComputerFacts, "s_GetCoreClasses", staticmethod(lambda: ()))
        patch.setattr(GpuAdapterProbe, "m_list_adapters", lambda _probe: ())
        patch.setattr(NpuProbe, "c_ReadRegistry", staticmethod(lambda: ()))
        patch.setattr(hardware_fact_reader, "os", SimpleNamespace(cpu_count=lambda: 12))
        yield
    except Exception:
        raise
    finally:
        patch.undo()


@pytest.fixture(scope="session", autouse=True)
def Guard_Real_Model_Assets() -> Iterator[None]:
    """Fail the session when a test changed a real model or recording; put old models back."""
    models = [Path(ModelAssetLocator.s_PathFor(spec)) for spec in ModelAssetCatalog.s_All()]
    recordings = RepositoryRoot.s_Find() / RecorderConstants.RECORDINGS_REL_DIR
    guard = RealFileGuard(models, recordings)
    try:
        yield
    except Exception:
        raise
    finally:
        changed = guard.m_restore()
        if changed:
            names = ", ".join(str(path) for path in changed)
            pytest.fail(f"A test changed real files: {names}; use tmp_path (old ones are restored)")


@pytest.fixture(scope="session", autouse=True)
def Isolate_User_Folders(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    """Code that asks for the user's settings folder gets a temporary one.

    On Linux and macOS the settings are in the home folder, which stays the real one.
    """
    patch = pytest.MonkeyPatch()
    try:
        folder = str(tmp_path_factory.mktemp("user_folders"))
        for name in (StorageConstants.ENV_LOCALAPPDATA, StorageConstants.ENV_XDG_CONFIG_HOME):
            patch.setenv(name, folder)
        for name in (StorageConstants.ENV_CONFIG_DIR, StorageConstants.FORMER_ENV_CONFIG_DIR):
            patch.delenv(name, raising=False)
        yield
    except Exception:
        raise
    finally:
        patch.undo()


@pytest.fixture(autouse=True)
def Fail_On_Node_Faults(request: pytest.FixtureRequest) -> Iterator[None]:
    """Fail a test in which a node could not process a block, unless it is marked for that.

    AudioNode.m_process catches every error and hands back its input, which is finite, free of
    clicks and at the right level: without this check a node that never works passes most tests.
    """
    watch = NodeFaultWatch()
    patch = pytest.MonkeyPatch()
    try:
        watch.m_install(patch)
        yield
        failures = watch.m_get_failures()
        if failures and request.node.get_closest_marker(NodeFaultWatch.MARKER) is None:
            pytest.fail(f"{len(failures)} blocks failed in a node, the first with {failures[0]}")
    except Exception:
        raise
    finally:
        patch.undo()


@pytest.fixture(name="logged_failures")
def Collect_Logged_Failures(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Return a list that gets 'message | exception | its cause' of every host log entry.

    The fields follow where an entry has some.
    """
    entries: list[str] = []

    def note(_severity: object, message: str, *details: object, **named: object) -> bool:
        """Keep one entry as text."""
        try:
            fields = details[1] if len(details) > 1 else None
            exc = details[2] if len(details) > 2 else named.get("exc")
            entry = f"{message} | {exc} | {getattr(exc, '__cause__', None)}"
            entries.append(f"{entry} | {fields}" if fields else entry)
            return True
        except Exception:
            raise
        finally:
            pass

    try:
        monkeypatch.setattr(RuntimeLog, "s_Write", note)
        return entries
    except Exception:
        raise
    finally:
        pass
