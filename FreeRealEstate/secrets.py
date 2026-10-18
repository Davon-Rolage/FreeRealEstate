"""Read secrets from files, with plain environment variables as a fallback.

Docker Compose bind-mounts each secret as its own file under ``SECRETS_DIR``
(``/run/secrets`` by default). Reading the value from a file keeps it out of
``docker inspect``, out of ``/proc/<pid>/environ`` and out of crash dumps, which
is the whole point: an environment variable is visible to any process that can
read the container's ``environ`` and to anyone who can run ``docker inspect``.

Precedence: a non-empty environment variable wins, so ``.env`` and
``docker compose run -e ...`` still work on a laptop where ``/run/secrets`` does
not exist. An empty string counts as "not set" - that is how the Compose file
blanks out the variable so the file is used in production.
"""

from __future__ import annotations

import os
from pathlib import Path

SECRETS_DIR = Path(os.environ.get("SECRETS_DIR", "/run/secrets"))


def read_secret(env_name: str, file_name: str, default: str = "") -> str:
    """Return the secret, preferring the environment, then the secret file."""
    value = os.environ.get(env_name, "").strip()
    if value:
        return value

    try:
        text = (SECRETS_DIR / file_name).read_text(encoding="utf-8").strip()
    except OSError:
        return default

    return text or default
