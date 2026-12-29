"""Minimal threaded Server-Sent-Events client used by the VAD hook API tests."""

import http.client
import json
import socket
import threading
import time


class SseTestClient:
    """Connects to an SSE route and records (receive_time, event, id, data) tuples."""

    def __init__(self, port: int, path: str) -> None:
        """Open the stream and start the reader thread."""
        try:
            self.m_events: list[tuple[float, str, str, dict]] = []
            self.m_comments: int = 0
            self.__m_error: Exception | None = None
            self.__m_stop: threading.Event = threading.Event()
            self.__m_conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5.0)
            self.__m_conn.request("GET", path, headers={"Accept": "text/event-stream"})
            # The response takes the socket over, so keep it for m_close.
            self.__m_socket: socket.socket = self.__m_conn.sock
            self.m_response = self.__m_conn.getresponse()
            self.__m_thread = threading.Thread(target=self.__m_read_loop, daemon=True)
            self.__m_thread.start()
        except Exception:
            raise
        finally:
            pass

    def __m_read_loop(self) -> int:
        """Parse SSE frames until closed."""
        try:
            ev, eid = "message", ""
            data: list[str] = []
            while not self.__m_stop.is_set():
                raw = self.m_response.fp.readline()
                if not raw:
                    break
                line = raw.decode("utf-8").rstrip("\r\n")
                if line.startswith(":"):
                    self.m_comments += 1
                elif line.startswith("event:"):
                    ev = line[6:].strip()
                elif line.startswith("id:"):
                    eid = line[3:].strip()
                elif line.startswith("data:"):
                    data.append(line[5:].removeprefix(" "))
                elif line == "" and data:
                    payload = json.loads("\n".join(data))
                    self.m_events.append((time.perf_counter(), ev, eid, payload))
                    ev, eid, data = "message", "", []
            return len(self.m_events)
        except Exception as exc:
            if not self.__m_stop.is_set():  # m_close itself breaks the read
                self.__m_error = exc
            return len(self.m_events)
        finally:
            pass

    def m_wait_for(self, count: int, timeout_s: float = 3.0, event: str = "vad") -> list:
        """Block until count events named `event` arrived (or timeout); return them.

        Raises when the reader failed and the events can no longer arrive.
        """
        try:
            end = time.monotonic() + timeout_s
            while True:
                error = self.__m_error  # read first: events before an error are all listed
                got = [e for e in self.m_events if e[1] == event]
                if len(got) >= count:
                    return got
                if error is not None:
                    raise AssertionError(f"SSE reader failed: {error!r}") from error
                if time.monotonic() >= end:
                    return got
                time.sleep(0.005)
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Stop reading and close the connection, so that the server sees the client leave."""
        try:
            self.__m_stop.set()
            if self.__m_socket.fileno() >= 0:
                self.__m_socket.shutdown(socket.SHUT_RDWR)  # wakes the reader
            self.__m_thread.join(timeout=2.0)
            self.m_response.close()
            self.__m_conn.close()
            return True
        except Exception:
            return False
        finally:
            pass
