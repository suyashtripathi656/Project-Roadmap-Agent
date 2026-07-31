"""Rate limiting configuration using SlowAPI."""

from __future__ import annotations

import os

from slowapi import Limiter
from slowapi.util import get_remote_address

# Default: 10 requests per hour per IP
_rate_limit = os.environ.get("RATE_LIMIT", "10/hour")

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[_rate_limit],
)
