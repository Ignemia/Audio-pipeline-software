"""Answers a request for the WAV file of one recorded track."""

import http.server

from src.api.api_route_constants import ApiRouteConstants
from src.api.enums import HttpMethod
from src.api.http_answer_sender import HttpAnswerSender
from src.api.http_handler_dependencies import HttpHandlerDependencies
from src.api.http_server_constants import HttpServerConstants
from src.api.mime_type_catalog import MimeTypeCatalog
from src.diagnostics import ApiActionLogger


class RecordingAudioResponder:
    """Sends the audio file of a recording, or says why there is none."""

    def __init__(
        self,
        request: http.server.BaseHTTPRequestHandler,
        dependencies: HttpHandlerDependencies,
    ) -> None:
        """Bind the request to answer and the services of its server."""
        try:
            self.__m_dependencies: HttpHandlerDependencies = dependencies
            self.__m_answers: HttpAnswerSender = HttpAnswerSender(request)
        except Exception:
            raise
        finally:
            pass

    def m_answer(self, clean_path: str) -> bool:
        """Serve GET /api/recordings/<rec_id>/audio/<track> as audio/wav."""
        try:
            if self.__m_dependencies.m_recording_controller is None:
                return self.__m_answers.m_send_error(
                    HttpServerConstants.HTTP_NOT_FOUND, HttpServerConstants.MSG_NO_RECORDINGS
                )
            prefix = ApiRouteConstants.ROUTE_RECORDING_AUDIO_PREFIX
            segment = ApiRouteConstants.ROUTE_RECORDING_AUDIO_SEGMENT
            remainder = clean_path[len(prefix) :]
            parts = remainder.split(segment)
            if len(parts) != 2:
                return self.__m_answers.m_send_error(
                    HttpServerConstants.HTTP_NOT_FOUND, HttpServerConstants.MSG_BAD_AUDIO_PATH
                )

            rec_id, track_name = parts[0], parts[1]
            res = self.__m_dependencies.m_recording_controller.m_resolve_audio_file(
                rec_id=rec_id, track_name=track_name
            )
            wav_path = res.m_get_data()
            if res.m_is_err() or wav_path is None:
                return self.__m_answers.m_send_json(
                    HttpServerConstants.HTTP_NOT_FOUND,
                    res.m_to_dict(),
                )
            try:
                wav_bytes = wav_path.read_bytes()
            except OSError as exc:
                ApiActionLogger.s_LogFailure(HttpMethod.GET.value, clean_path, exc)
                return self.__m_answers.m_send_error(
                    HttpServerConstants.HTTP_INTERNAL_ERROR, HttpServerConstants.MSG_WAV_UNREADABLE
                )
            return self.__m_answers.m_send_bytes(
                status_code=HttpServerConstants.HTTP_OK,
                content_type=MimeTypeCatalog.MIME_MAP[".wav"],
                data=wav_bytes,
            )
        except Exception as exc:
            ApiActionLogger.s_LogFailure(HttpMethod.GET.value, clean_path, exc)
            return self.__m_answers.m_send_error(
                HttpServerConstants.HTTP_INTERNAL_ERROR, HttpServerConstants.MSG_REQUEST_FAILED
            )
        finally:
            pass
