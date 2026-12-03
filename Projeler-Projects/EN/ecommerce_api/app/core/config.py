import os

from dotenv import load_dotenv

load_dotenv()


def get_required_env(name: str, min_bytes: int = 0) -> str:
    """Return a required environment variable, validating an optional minimum byte length."""
    value = os.getenv(name, "")
    if not value:
        raise RuntimeError(f"{name} environment variable must be set")
    if min_bytes and len(value.encode("utf-8")) < min_bytes:
        raise RuntimeError(f"{name} must contain at least {min_bytes} bytes")
    return value
