"""The SSE client of the tests reads frames as the standard says and reports its failures."""

import socket
import threading

import pytest

from tests.support.sse_test_client import SseTestClient


class TestSseTestClient:
    """A raw loopback socket plays the server."""

    @staticmethod
    def c_Serve(body: bytes) -> tuple[SseTestClient, threading.Thread]:
        """Answer one GET with an event stream that holds body and then ends."""
        try:
            listener = socket.create_server(("127.0.0.1", 0))

            def answer() -> None:
                """Send the whole reply to the one client."""
                with listener, listener.accept()[0] as peer:
                    peer.recv(4096)
                    peer.sendall(
                        b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\n"
                        b"Connection: close\r\n\r\n" + body
                    )

            server = threading.Thread(target=answer, daemon=True)
            server.start()
            return SseTestClient(listener.getsockname()[1], "/stream"), server
        except Exception:
            raise
        finally:
            pass

    def test_several_data_lines_are_joined_with_line_breaks(self) -> None:
        """Two halves of a JSON text make one event."""
        try:
            client, server = self.c_Serve(b'event: vad\ndata: {"text":\ndata: "a b"}\n\n')
            try:
                assert client.m_wait_for(1)[0][3] == {"text": "a b"}
            finally:
                client.m_close()
                server.join(5.0)
        except Exception:
            raise
        finally:
            pass

    def test_a_frame_that_cannot_be_read_is_reported(self) -> None:
        """The waiting test is told the cause instead of seeing no event."""
        try:
            client, server = self.c_Serve(b"event: vad\ndata: {broken\n\n")
            try:
                with pytest.raises(AssertionError, match="JSONDecodeError"):
                    client.m_wait_for(1)
            finally:
                client.m_close()
                server.join(5.0)
        except Exception:
            raise
        finally:
            pass
