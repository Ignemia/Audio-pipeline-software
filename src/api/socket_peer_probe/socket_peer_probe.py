"""Notices a client that left while there is nothing to write to it."""

import select
import socket


class SocketPeerProbe:
    """Looks at a socket whose client has sent all it will, without blocking."""

    @staticmethod
    def s_HasLeft(connection: socket.socket) -> bool:
        """Return True when the peer has closed or reset the connection."""
        try:
            readable, _writable, _failed = select.select([connection], [], [], 0.0)
            # Readable with nothing to read is the end of the connection.
            return bool(readable) and not connection.recv(1, socket.MSG_PEEK)
        except (OSError, ValueError):
            return True
        finally:
            pass
