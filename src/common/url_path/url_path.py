"""The path of a request URL, as routes and files are matched."""


class UrlPath:
    """Cleans the path part of a request URL."""

    @staticmethod
    def s_Clean(raw_path: str) -> str:
        """Return the path without query, fragment and trailing slash ('/' at least)."""
        try:
            return raw_path.split("?")[0].split("#")[0].rstrip("/") or "/"
        except Exception:
            return "/"
        finally:
            pass
