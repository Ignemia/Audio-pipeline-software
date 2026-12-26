"""A live server with the routes wired as the application wires them, plus the origin guard."""

import json
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from src.api import ApiRouter, HostOriginGuard, HttpControlServerService
from src.app.settings_api_wiring import SettingsApiWiring
from src.config import RuntimeEnvironmentPolicy
from tests.support.persistent_api_harness import PersistentApiHarness


class EqPresetApiHarness:
    """A second server on a free loopback port over a PersistentApiHarness."""

    def __init__(self, folder: Path) -> None:
        """Start both servers on a settings file inside folder."""
        try:
            self.m_base: PersistentApiHarness = PersistentApiHarness(
                folder / "config", folder / "recordings"
            )
            router = ApiRouter()
            assert SettingsApiWiring.s_Register(
                router,
                self.m_base.m_state_store,
                self.m_base.m_hydrator,
                self.m_base.m_graph,
                RuntimeEnvironmentPolicy(),
                lambda: True,
                threading.RLock(),
            )
            self.m_port: int = PersistentApiHarness.s_FreePort()
            self.m_server: HttpControlServerService = HttpControlServerService(
                host="127.0.0.1",
                port=self.m_port,
                api_router=router,
                origin_guard=HostOriginGuard.s_Build("127.0.0.1"),
            )
            assert self.m_server.m_start().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def m_call(
        self,
        method: str,
        path: str,
        body: object = None,
        origin: str | None = None,
    ) -> tuple[int, Any]:
        """Send a request and return the status and the decoded envelope."""
        try:
            raw = body if isinstance(body, bytes) else None
            if raw is None and body is not None:
                raw = json.dumps(body).encode("utf-8")
            headers = {"Content-Type": "application/json"}
            if origin is not None:
                headers["Origin"] = origin
            url = f"http://127.0.0.1:{self.m_port}{path}"
            request = urllib.request.Request(url, data=raw, headers=headers, method=method)
            try:
                with urllib.request.urlopen(request, timeout=5) as response:
                    return (response.status, json.loads(response.read().decode("utf-8")))
            except urllib.error.HTTPError as error:
                return (error.code, json.loads(error.read().decode("utf-8")))
        except Exception:
            raise
        finally:
            pass

    def m_shutdown(self) -> bool:
        """Stop both servers."""
        try:
            self.m_server.m_stop()
            return self.m_base.m_shutdown()
        except Exception:
            raise
        finally:
            pass
