"""Unit tests for HostOriginGuard (DNS-rebinding and cross-site protection)."""

from src.api import HostOriginGuard


class TestHostOriginGuard:
    """T-M04-13: Host/Origin allow-list for streaming and debug endpoints."""

    def test_allows_loopback_names_with_any_port(self) -> None:
        """localhost, 127.0.0.1 and [::1] pass regardless of port and case."""
        try:
            guard = HostOriginGuard.s_Build("127.0.0.1")
            assert guard.m_is_allowed("localhost:8765", None)
            assert guard.m_is_allowed("127.0.0.1:9000", None)
            assert guard.m_is_allowed("[::1]:8765", None)
            assert guard.m_is_allowed("LOCALHOST", None)
        except Exception:
            raise
        finally:
            pass

    def test_rejects_foreign_host_and_missing_host(self) -> None:
        """DNS-rebinding hosts and absent Host headers are refused."""
        try:
            guard = HostOriginGuard.s_Build("127.0.0.1")
            assert not guard.m_is_allowed("evil.example", None)
            assert not guard.m_is_allowed("evil.example:8765", None)
            assert not guard.m_is_allowed("127.0.0.1.evil.example", None)
            assert not guard.m_is_allowed(None, None)
            assert not guard.m_is_allowed("", None)
        except Exception:
            raise
        finally:
            pass

    def test_origin_must_be_allowed_when_present(self) -> None:
        """Same-origin passes, cross-site and opaque origins fail."""
        try:
            guard = HostOriginGuard.s_Build("127.0.0.1")
            assert guard.m_is_allowed("127.0.0.1:8765", "http://127.0.0.1:8765")
            assert guard.m_is_allowed("localhost:8765", "http://localhost:8765")
            assert not guard.m_is_allowed("127.0.0.1:8765", "https://evil.example")
            assert not guard.m_is_allowed("127.0.0.1:8765", "null")
            assert not guard.m_is_allowed("127.0.0.1:8765", "not a url [")
        except Exception:
            raise
        finally:
            pass

    def test_page_of_another_local_server_is_refused(self) -> None:
        """An Origin with our hostname passes only with our scheme and our port."""
        try:
            guard = HostOriginGuard.s_Build("127.0.0.1")
            assert not guard.m_is_allowed("localhost:8765", "http://localhost:3000")
            assert not guard.m_is_allowed("localhost:8765", "http://localhost")
            assert not guard.m_is_allowed("localhost:8765", "https://localhost:8765")
            assert not guard.m_is_allowed("localhost:8765", "http://localhost:99999")
            assert guard.m_is_allowed("localhost", "http://localhost")
            assert guard.m_is_allowed("[::1]:8765", "http://[::1]:8765")
        except Exception:
            raise
        finally:
            pass

    def test_fetch_site_must_be_the_own_page_when_present(self) -> None:
        """The own page and a typed address pass; another site or another local port do not."""
        try:
            guard = HostOriginGuard.s_Build("127.0.0.1")
            assert guard.m_is_allowed("127.0.0.1:8765", None, "same-origin")
            assert guard.m_is_allowed("127.0.0.1:8765", None, "none")
            assert not guard.m_is_allowed("127.0.0.1:8765", None, "cross-site")
            assert not guard.m_is_allowed("127.0.0.1:8765", None, "same-site")
        except Exception:
            raise
        finally:
            pass

    def test_configured_bind_host_is_allowed(self) -> None:
        """A concrete --http-host joins the allow-list."""
        try:
            guard = HostOriginGuard.s_Build("192.168.1.20")
            assert guard.m_is_allowed("192.168.1.20:8765", None)
            assert "192.168.1.20" in guard.m_get_allowed_hosts()
        except Exception:
            raise
        finally:
            pass

    def test_wildcard_bind_adds_nothing(self) -> None:
        """0.0.0.0 and :: never become allowed Host values."""
        try:
            for wildcard in ("0.0.0.0", "::", ""):
                guard = HostOriginGuard.s_Build(wildcard)
                assert guard.m_get_allowed_hosts() == frozenset({"localhost", "127.0.0.1", "::1"})
                assert not guard.m_is_allowed("0.0.0.0:8765", None)
        except Exception:
            raise
        finally:
            pass

    def test_parse_hostname_variants(self) -> None:
        """Host headers and Origin URLs reduce to a lower-case hostname."""
        try:
            assert HostOriginGuard.c_ParseHostname("Example.COM:80") == "example.com"
            assert HostOriginGuard.c_ParseHostname("[::1]:8765") == "::1"
            assert HostOriginGuard.c_ParseHostname("http://localhost:8765") == "localhost"
            assert HostOriginGuard.c_ParseHostname("[::1") == ""
            assert HostOriginGuard.c_ParseHostname("") == ""
        except Exception:
            raise
        finally:
            pass
