"""Enumerations for the HTTP control API routing and embedded server lifecycle."""

from enum import Enum


class HttpMethod(Enum):
    """Supported HTTP verbs for REST API routing."""

    GET = "GET"
    HEAD = "HEAD"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    OPTIONS = "OPTIONS"


class HttpServerStatus(Enum):
    """Lifecycle states of the HTTP server daemon."""

    NOT_INITIATED = "NOT_INITIATED"
    STOPPED = "STOPPED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    STOPPING = "STOPPING"
    ERROR = "ERROR"


__all__ = [
    "HttpMethod",
    "HttpServerStatus",
]
