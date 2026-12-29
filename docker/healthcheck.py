"""Docker health check: exit 0 when the app in this container answers GET /api/health with 200."""

import http.client
import os

ANSWER_TIMEOUT_S = 3


def Health_Exit_Code() -> int:
    """Ask the port that the entrypoint started the app on; a proxy setting is ignored."""
    link: http.client.HTTPConnection | None = None
    try:
        port = int(os.environ["SIMPLY_VOICE_CONTAINER_PORT"])
        link = http.client.HTTPConnection("127.0.0.1", port, timeout=ANSWER_TIMEOUT_S)
        link.request("GET", "/api/health")
        status = link.getresponse().status
        print(f"/api/health answered {status}")
        return 0 if status == http.client.OK else 1
    except (KeyError, ValueError, OSError, http.client.HTTPException) as exc:
        print(f"/api/health did not answer: {exc}")
        return 1
    finally:
        if link is not None:
            link.close()


if __name__ == "__main__":
    raise SystemExit(Health_Exit_Code())
