from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings

if settings.rate_limit_enabled:
    limiter = Limiter(key_func=get_remote_address)
else:
    limiter = None


def rate_limit(limit: str):
    if limiter is None:
        def passthrough(func):
            return func
        return passthrough
    return limiter.limit(limit)
