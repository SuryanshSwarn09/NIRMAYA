"""Rate limiting middleware and token bucket engine for NIRMAYA API.

Provides sliding-window token-bucket rate limiting across:
1. Authentication endpoints (/api/v1/auth/*) - strict brute-force protection.
2. Clinical & Data endpoints (/api/v1/*) - general API stability protection.
3. System probes & docs exemptions (/api/v1/health, /docs, etc.).
"""

import time
import math
import asyncio
import threading
from typing import Dict, Tuple, Optional
from datetime import datetime, timezone
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse
from app.core.config import settings
from app.core.logging import logger


class TokenBucket:
    """Thread/coroutine safe token bucket rate tracker."""

    def __init__(self, capacity: int, refill_rate_per_sec: float):
        self.capacity = float(capacity)
        self.refill_rate = refill_rate_per_sec
        self.tokens = float(capacity)
        self.last_updated = time.time()
        self._lock = threading.Lock()

    async def consume(self, amount: float = 1.0) -> Tuple[bool, int, int]:
        """Attempt to consume tokens.

        Returns:
            Tuple of (is_allowed, remaining_tokens, retry_after_seconds)
        """
        with self._lock:
            now = time.time()
            elapsed = now - self.last_updated
            self.last_updated = now

            # Replenish tokens based on elapsed time
            self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)

            if self.tokens >= amount:
                self.tokens -= amount
                remaining = max(0, int(self.tokens))
                return True, remaining, 0
            else:
                deficit = amount - self.tokens
                retry_after = max(1, math.ceil(deficit / self.refill_rate))
                return False, 0, retry_after


class RateLimiter:
    """Central registry and policy manager for API rate limits."""

    EXEMPT_PATHS = {
        "/",
        "/docs",
        "/redoc",
        "/openapi.json",
        f"{settings.API_V1_STR}/openapi.json",
        f"{settings.API_V1_STR}/health",
        f"{settings.API_V1_STR}/health/live",
        f"{settings.API_V1_STR}/health/ready",
        f"{settings.API_V1_STR}/meta",
    }

    def __init__(self):
        self._buckets: Dict[str, TokenBucket] = {}
        self._lock = threading.Lock()
        self._redis = None
        self._redis_failed = False

    async def _check_redis(self, bucket_key: str, limit: int) -> Optional[Tuple[bool, int, int, int]]:
        """Optional shared Redis fixed-window limiter; returns None to fall back in-memory."""
        if not settings.REDIS_ENABLED or not settings.REDIS_URL or self._redis_failed:
            return None
        try:
            if self._redis is None:
                import redis.asyncio as aioredis
                self._redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
            window_key = f"rl:{bucket_key}:{int(time.time()) // 60}"
            count = await self._redis.incr(window_key)
            if count == 1:
                await self._redis.expire(window_key, 60)
            allowed = count <= limit
            remaining = max(0, limit - int(count))
            retry_after = 0 if allowed else max(1, 60 - (int(time.time()) % 60))
            return allowed, limit, remaining, retry_after
        except Exception as exc:
            self._redis_failed = True
            logger.warning(f"Redis rate limiter unavailable, falling back to in-memory: {exc}")
            return None

    def clear(self) -> None:
        """Clear all active rate limit buckets (useful for test resets)."""
        with self._lock:
            self._buckets.clear()

    def _resolve_bucket_params(self, path: str) -> Tuple[str, int]:
        """Determine rate limit tier based on request path.

        Returns:
            Tuple of (tier_name, capacity_per_minute)
        """
        if path.startswith(f"{settings.API_V1_STR}/auth"):
            return "auth", settings.RATE_LIMIT_AUTH_PER_MINUTE
        return "api", settings.RATE_LIMIT_API_PER_MINUTE

    def _get_client_identifier(self, request: Request) -> str:
        """Derive client identifier from IP and Authorization token sub claim if available."""
        # Check IP address (accounting for reverse proxies)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()
        elif request.client:
            client_ip = request.client.host
        else:
            client_ip = "127.0.0.1"

        # Check if Authorization Bearer token is provided
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1]
            token_fingerprint = str(abs(hash(token)) % 1000000)
            return f"{client_ip}:token:{token_fingerprint}"

        # Check if authenticated user subject is attached to request state
        user_sub = getattr(request.state, "user_sub", None)
        if user_sub:
            return f"{client_ip}:{user_sub}"

        return client_ip

    async def check(self, request: Request) -> Tuple[bool, int, int, int]:
        """Assess whether the inbound request conforms to rate limits.

        Returns:
            Tuple of (is_allowed, limit, remaining, retry_after)
        """
        path = request.url.path

        # Bypass rate limiting if disabled or path is exempt
        if not settings.RATE_LIMIT_ENABLED or path in self.EXEMPT_PATHS:
            return True, settings.RATE_LIMIT_API_PER_MINUTE, settings.RATE_LIMIT_API_PER_MINUTE, 0

        tier, limit = self._resolve_bucket_params(path)
        client_id = self._get_client_identifier(request)
        bucket_key = f"{tier}:{client_id}"

        redis_result = await self._check_redis(bucket_key, limit)
        if redis_result is not None:
            return redis_result

        refill_rate = limit / 60.0

        with self._lock:
            if bucket_key not in self._buckets:
                self._buckets[bucket_key] = TokenBucket(
                    capacity=limit,
                    refill_rate_per_sec=refill_rate,
                )
            bucket = self._buckets[bucket_key]

        allowed, remaining, retry_after = await bucket.consume(1.0)
        return allowed, limit, remaining, retry_after


# Global singleton rate limiter instance
rate_limiter = RateLimiter()


class RateLimitingMiddleware(BaseHTTPMiddleware):
    """FastAPI/Starlette middleware enforcing token-bucket rate limiting."""

    async def dispatch(self, request: Request, call_next) -> Response:
        allowed, limit, remaining, retry_after = await rate_limiter.check(request)

        # Calculate standard rate limit headers
        now_epoch = int(time.time())
        reset_epoch = now_epoch + (retry_after if not allowed else 60)

        if not allowed:
            logger.warning(
                f"Rate limit exceeded: {request.client.host if request.client else 'unknown'} "
                f"requested {request.url.path} (Limit: {limit}/min, Retry-After: {retry_after}s)"
            )
            response = JSONResponse(
                status_code=429,
                content={
                    "success": False,
                    "error_code": "RATE_LIMIT_EXCEEDED",
                    "message": f"Too many requests. Rate limit exceeded ({limit} requests/min). Please retry after {retry_after} second(s).",
                    "details": {
                        "retry_after": retry_after,
                        "limit": limit,
                        "window_seconds": 60,
                    },
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(reset_epoch),
                },
            )
            return response

        # Proceed with normal request dispatch
        response: Response = await call_next(request)

        # Append rate limit telemetry headers to successful responses (if path was tracked)
        if request.url.path not in rate_limiter.EXEMPT_PATHS and settings.RATE_LIMIT_ENABLED:
            response.headers["X-RateLimit-Limit"] = str(limit)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            response.headers["X-RateLimit-Reset"] = str(reset_epoch)

        return response
