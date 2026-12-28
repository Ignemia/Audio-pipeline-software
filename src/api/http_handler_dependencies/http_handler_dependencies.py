"""Everything the request handler of one server works with."""

import threading
from dataclasses import dataclass

from src.api.api_router import ApiRouter
from src.api.host_origin_guard import HostOriginGuard
from src.api.i_recording_file_resolver import IRecordingFileResolver
from src.api.i_sse_stream_service import ISseStreamService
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
