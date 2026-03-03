"""
Circuit breaker pattern implementation for external service calls.

Provides resilient API calls with automatic failure detection and recovery.
"""

import asyncio
import logging
import time
from enum import Enum
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class CircuitState(str, Enum):
    """Circuit breaker states."""

    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing recovery


class CircuitBreakerOpenError(Exception):
    """Exception raised when circuit breaker is open."""

    pass


class CircuitBreaker:
    """
    Circuit breaker for external API calls.

    Implements the circuit breaker pattern to prevent cascading failures:
    - CLOSED: Normal operation, requests pass through
    - OPEN: Too many failures, reject requests immediately
    - HALF_OPEN: Testing if service recovered, allow limited requests

    Args:
        failure_threshold: Number of failures before opening circuit
        timeout: Request timeout in seconds
        recovery_timeout: Time to wait before attempting recovery (seconds)
        success_threshold: Successful calls needed in HALF_OPEN to close circuit
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        timeout: int = 60,
        recovery_timeout: int = 300,
        success_threshold: int = 2,
    ):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.recovery_timeout = recovery_timeout
        self.success_threshold = success_threshold

        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[float] = None
        self.state = CircuitState.CLOSED

        logger.info(
            f"Circuit breaker initialized: failure_threshold={failure_threshold}, "
            f"timeout={timeout}s, recovery_timeout={recovery_timeout}s"
        )

    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute function with circuit breaker protection.

        Args:
            func: Async function to execute
            *args: Positional arguments for function
            **kwargs: Keyword arguments for function

        Returns:
            Function result if successful

        Raises:
            CircuitBreakerOpenError: If circuit is open
            asyncio.TimeoutError: If function times out
            Exception: Original exception from function
        """
        # Check circuit state
        if self.state == CircuitState.OPEN:
            if self._should_attempt_recovery():
                logger.info("Circuit breaker transitioning to HALF_OPEN for recovery test")
                self.state = CircuitState.HALF_OPEN
                self.success_count = 0
            else:
                time_since_failure = time.time() - (self.last_failure_time or 0)
                wait_time = self.recovery_timeout - time_since_failure
                raise CircuitBreakerOpenError(
                    f"Circuit breaker is OPEN. Service unavailable. "
                    f"Retry in {wait_time:.0f} seconds."
                )

        try:
            # Execute function with timeout
            result = await asyncio.wait_for(func(*args, **kwargs), timeout=self.timeout)

            # Handle success based on state
            if self.state == CircuitState.HALF_OPEN:
                self.success_count += 1
                logger.debug(
                    f"Circuit breaker HALF_OPEN: success {self.success_count}/{self.success_threshold}"
                )

                if self.success_count >= self.success_threshold:
                    logger.info("Circuit breaker closing after successful recovery")
                    self._close_circuit()
            elif self.state == CircuitState.CLOSED:
                # Reset failure count on success
                if self.failure_count > 0:
                    logger.debug("Circuit breaker: resetting failure count after success")
                    self.failure_count = 0

            return result

        except asyncio.TimeoutError:
            logger.warning(f"Circuit breaker: request timeout after {self.timeout}s")
            self._record_failure()
            raise

        except Exception as e:
            logger.warning(f"Circuit breaker: request failed with {type(e).__name__}: {str(e)}")
            self._record_failure()
            raise

    def _should_attempt_recovery(self) -> bool:
        """Check if enough time has passed to attempt recovery."""
        if self.last_failure_time is None:
            return True
        return time.time() - self.last_failure_time >= self.recovery_timeout

    def _record_failure(self):
        """Record a failure and potentially open the circuit."""
        self.failure_count += 1
        self.last_failure_time = time.time()

        if self.state == CircuitState.HALF_OPEN:
            logger.warning("Circuit breaker: recovery attempt failed, reopening circuit")
            self._open_circuit()
        elif self.failure_count >= self.failure_threshold:
            logger.error(
                f"Circuit breaker: failure threshold reached ({self.failure_count}), opening circuit"
            )
            self._open_circuit()
        else:
            logger.debug(
                f"Circuit breaker: failure {self.failure_count}/{self.failure_threshold}"
            )

    def _open_circuit(self):
        """Open the circuit to prevent further requests."""
        self.state = CircuitState.OPEN
        self.success_count = 0
        logger.error(
            f"Circuit breaker OPEN. Service will be unavailable for {self.recovery_timeout}s"
        )

    def _close_circuit(self):
        """Close the circuit to resume normal operation."""
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        logger.info("Circuit breaker CLOSED. Service restored to normal operation")

    def get_state(self) -> dict:
        """
        Get current circuit breaker state.

        Returns:
            Dict with state, failure_count, and last_failure_time
        """
        return {
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "last_failure_time": self.last_failure_time,
        }

    def reset(self):
        """Manually reset circuit breaker to CLOSED state."""
        logger.info("Circuit breaker manually reset")
        self._close_circuit()
