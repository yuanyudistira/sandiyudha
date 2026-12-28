"""The accepted HTTP origin for the F1-A local proxy."""

from urllib.parse import urlsplit


def validate_loopback_endpoint(url: str) -> tuple[str, int]:
    """Accept a canonical HTTP origin with a literal loopback address."""
    if (
        not isinstance(url, str)
        or not url.startswith("http://")
        or any(ord(char) < 33 or ord(char) > 126 for char in url)
        or any(char in url for char in "?#\\")
    ):
        raise ValueError("UNSAFE_ENDPOINT")
    try:
        parts = urlsplit(url)
        host = parts.hostname
        port = parts.port
    except ValueError:
        raise ValueError("UNSAFE_ENDPOINT") from None
    if host not in ("127.0.0.1", "::1") or parts.path not in ("", "/"):
        raise ValueError("UNSAFE_ENDPOINT")
    authority = "127.0.0.1" if host == "127.0.0.1" else "[::1]"
    if port is not None:
        if port < 1:
            raise ValueError("UNSAFE_ENDPOINT")
        authority = f"{authority}:{port}"
    if parts.netloc != authority:
        raise ValueError("UNSAFE_ENDPOINT")
    return host, port if port is not None else 80
