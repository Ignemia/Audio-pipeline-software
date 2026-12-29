"""Host/Origin allow-list for every API route (DNS-rebinding, cross-site)."""

from urllib.parse import urlsplit


class HostOriginGuard:
    """Allow-list of hostnames (loopback, configured bind host); Origin also needs our port."""

    LOOPBACK_HOSTS: frozenset[str] = frozenset({"localhost", "127.0.0.1", "::1"})
    WILDCARD_HOSTS: frozenset[str] = frozenset({"", "0.0.0.0", "::"})  # noqa: S104
    # What a browser sends as Sec-Fetch-Site for the app's own page and for an address the user
    # typed.
    OWN_FETCH_SITES: frozenset[str] = frozenset({"same-origin", "none"})

    OWN_SCHEME: str = "http"
    DEFAULT_PORT: int = 80  # a browser leaves it out of Host and Origin

    def __init__(self, allowed_hosts: frozenset[str]) -> None:
        """Store the immutable set of allowed lower-case hostnames."""
        try:
            self.__m_allowed_hosts: frozenset[str] = allowed_hosts
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Build(http_host: str) -> "HostOriginGuard":
        """Create a guard from the configured --http-host (wildcard binds add nothing)."""
        try:
            allowed = set(HostOriginGuard.LOOPBACK_HOSTS)
            configured = HostOriginGuard.c_ParseHostname(http_host)
            if configured and configured not in HostOriginGuard.WILDCARD_HOSTS:
                allowed.add(configured)
            return HostOriginGuard(frozenset(allowed))
        except Exception:
            return HostOriginGuard(HostOriginGuard.LOOPBACK_HOSTS)
        finally:
            pass

    @staticmethod
    def c_ParseHostname(value: str) -> str:
        """Return the lower-case hostname of 'host:port', '[::1]:port' or an Origin URL."""
        try:
            if not value:
                return ""
            text = value.strip()
            split = urlsplit(text if "://" in text else "//" + text)
            return (split.hostname or "").lower()
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def c_IsOwnAddress(host: str, origin: str) -> bool:
        """Whether an Origin has the scheme and the port under which this server was called."""
        try:
            own_port = urlsplit("//" + host.strip()).port or HostOriginGuard.DEFAULT_PORT
            page = urlsplit(origin.strip())
            if page.scheme != HostOriginGuard.OWN_SCHEME:
                return False
            return (page.port or HostOriginGuard.DEFAULT_PORT) == own_port
        except Exception:
            return False
        finally:
            pass

    def m_is_allowed(
        self, host: str | None, origin: str | None, fetch_site: str | None = None
    ) -> bool:
        """Host must be allowed, and so must Origin and Sec-Fetch-Site where they are sent.

        The page of another local web server has our hostname, but not our port.
        Browsers send no Origin for the <img> and <audio> of a foreign page, only Sec-Fetch-Site.
        """
        try:
            if not host:
                return False
            if HostOriginGuard.c_ParseHostname(host) not in self.__m_allowed_hosts:
                return False
            if fetch_site is not None and fetch_site not in HostOriginGuard.OWN_FETCH_SITES:
                return False
            if origin is None:
                return True
            if not HostOriginGuard.c_IsOwnAddress(host, origin):
                return False
            return HostOriginGuard.c_ParseHostname(origin) in self.__m_allowed_hosts
        except Exception:
            return False
        finally:
            pass

    def m_get_allowed_hosts(self) -> frozenset[str]:
        """Return the allowed hostnames (for status endpoints)."""
        try:
            return self.__m_allowed_hosts
        except Exception:
            return frozenset()
        finally:
            pass
