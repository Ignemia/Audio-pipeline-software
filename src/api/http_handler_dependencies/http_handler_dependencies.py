"""Everything the request handler of one server works with."""

import socket
import threading
from dataclasses import dataclass, field

from src.api.api_router import ApiRouter
from src.api.deadline_socket_reader import DeadlineSocketReader
from src.api.host_origin_guard import HostOriginGuard
from src.api.http_server_constants import HttpServerConstants
from src.api.i_recording_file_resolver import IRecordingFileResolver
from src.api.i_sse_stream_service import ISseStreamService
from src.api.request_gate import RequestGate
from src.api.static_asset_service import StaticAssetService
from src.audio import BrowserAudioStreamService


@dataclass(frozen=True)
class HttpHandlerDependencies:
    """The bound services of one server; None switches off what needs that service."""

    m_static_service: StaticAssetService
    m_shutdown_flag: threading.Event
    m_timeout_s: float
    m_api_router: ApiRouter | None = None
    m_browser_audio_stream: BrowserAudioStreamService | None = None
    m_recording_controller: IRecordingFileResolver | None = None
    m_origin_guard: HostOriginGuard | None = None
    m_streams: tuple[ISseStreamService, ...] = ()
    m_request_gate: RequestGate = field(default_factory=RequestGate)
    m_refusal_logged: threading.Event = field(default_factory=threading.Event)  # slots full
    m_connection_slots: threading.BoundedSemaphore = field(  # one per open connection
        default_factory=lambda: threading.BoundedSemaphore(
            HttpServerConstants.MAX_OPEN_CONNECTIONS
        )
    )

    def m_new_input_reader(self, connection: socket.socket) -> DeadlineSocketReader:
        """Input of one connection, with the idle timeout and the time of a whole request."""
        try:
            return DeadlineSocketReader(
                connection, self.m_timeout_s, HttpServerConstants.REQUEST_TIMEOUT_SECONDS
            )
        except Exception:
            raise
        finally:
            pass
