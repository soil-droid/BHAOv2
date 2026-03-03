"""
Middleware for the FastAPI application.
"""

import logging
import time
import uuid
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Middleware to add request ID to all requests."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add request ID to request state."""
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id

        return response


class TimingMiddleware(BaseHTTPMiddleware):
    """Middleware to track request processing time."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Track request processing time."""
        start_time = time.time()

        response = await call_next(request)

        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = str(process_time)

        return response


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware to track API request metrics."""

    def __init__(self, app, metrics_tracker=None):
        """
        Initialize metrics middleware.

        Args:
            app: FastAPI application
            metrics_tracker: MetricsTracker instance
        """
        super().__init__(app)
        self.metrics_tracker = metrics_tracker

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Track API request metrics."""
        if not self.metrics_tracker:
            return await call_next(request)

        start_time = time.time()
        error_code = None

        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as e:
            status_code = 500
            error_code = type(e).__name__
            raise
        finally:
            duration_ms = (time.time() - start_time) * 1000

            # Get request ID from state
            request_id = getattr(request.state, "request_id", None)

            # Get user ID if authenticated
            user_id = getattr(request.state, "user_id", None)

            # Track metrics
            try:
                await self.metrics_tracker.track_api_request(
                    endpoint=request.url.path,
                    method=request.method,
                    status_code=status_code,
                    duration_ms=duration_ms,
                    request_id=request_id,
                    user_id=user_id,
                    error_code=error_code,
                )
            except Exception as e:
                logger.error(f"Failed to track API metrics: {str(e)}")

        return response
