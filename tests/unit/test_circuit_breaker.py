"""
Unit tests for circuit breaker implementation.
"""

import asyncio
import pytest

from src.utils.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerOpenError,
    CircuitState,
)


class TestCircuitBreaker:
    """Test circuit breaker functionality."""

    @pytest.mark.asyncio
    async def test_circuit_breaker_closed_state_success(self):
        """Test circuit breaker allows requests in CLOSED state."""
        cb = CircuitBreaker(failure_threshold=3, timeout=5)

        async def successful_call():
            return "success"

        result = await cb.call(successful_call)
        assert result == "success"
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0

    @pytest.mark.asyncio
    async def test_circuit_breaker_opens_after_threshold(self):
        """Test circuit breaker opens after failure threshold."""
        cb = CircuitBreaker(failure_threshold=3, timeout=5, recovery_timeout=10)

        async def failing_call():
            raise Exception("Service error")

        # Fail 3 times to reach threshold
        for i in range(3):
            with pytest.raises(Exception):
                await cb.call(failing_call)

        # Circuit should now be OPEN
        assert cb.state == CircuitState.OPEN
        assert cb.failure_count == 3

        # Next call should raise CircuitBreakerOpenError
        with pytest.raises(CircuitBreakerOpenError) as exc_info:
            await cb.call(failing_call)

        assert "Circuit breaker is OPEN" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_circuit_breaker_timeout(self):
        """Test circuit breaker handles timeouts."""
        cb = CircuitBreaker(failure_threshold=2, timeout=1)

        async def slow_call():
            await asyncio.sleep(2)
            return "too slow"

        # Should timeout
        with pytest.raises(asyncio.TimeoutError):
            await cb.call(slow_call)

        assert cb.failure_count == 1

    @pytest.mark.asyncio
    async def test_circuit_breaker_half_open_recovery(self):
        """Test circuit breaker transitions to HALF_OPEN and recovers."""
        cb = CircuitBreaker(
            failure_threshold=2, timeout=5, recovery_timeout=1, success_threshold=2
        )

        async def failing_call():
            raise Exception("Service error")

        async def successful_call():
            return "success"

        # Fail twice to open circuit
        for i in range(2):
            with pytest.raises(Exception):
                await cb.call(failing_call)

        assert cb.state == CircuitState.OPEN

        # Wait for recovery timeout
        await asyncio.sleep(1.1)

        # Next call should transition to HALF_OPEN
        result = await cb.call(successful_call)
        assert result == "success"
        assert cb.state == CircuitState.HALF_OPEN
        assert cb.success_count == 1

        # Second success should close circuit
        result = await cb.call(successful_call)
        assert result == "success"
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0

    @pytest.mark.asyncio
    async def test_circuit_breaker_half_open_failure(self):
        """Test circuit breaker reopens if HALF_OPEN attempt fails."""
        cb = CircuitBreaker(
            failure_threshold=2, timeout=5, recovery_timeout=1, success_threshold=2
        )

        async def failing_call():
            raise Exception("Service error")

        # Fail twice to open circuit
        for i in range(2):
            with pytest.raises(Exception):
                await cb.call(failing_call)

        assert cb.state == CircuitState.OPEN

        # Wait for recovery timeout
        await asyncio.sleep(1.1)

        # Next call should transition to HALF_OPEN but fail
        with pytest.raises(Exception):
            await cb.call(failing_call)

        # Circuit should reopen
        assert cb.state == CircuitState.OPEN

    @pytest.mark.asyncio
    async def test_circuit_breaker_resets_failure_count_on_success(self):
        """Test circuit breaker resets failure count after success."""
        cb = CircuitBreaker(failure_threshold=3, timeout=5)

        async def failing_call():
            raise Exception("Service error")

        async def successful_call():
            return "success"

        # Fail once
        with pytest.raises(Exception):
            await cb.call(failing_call)

        assert cb.failure_count == 1

        # Succeed
        result = await cb.call(successful_call)
        assert result == "success"
        assert cb.failure_count == 0
        assert cb.state == CircuitState.CLOSED

    @pytest.mark.asyncio
    async def test_circuit_breaker_get_state(self):
        """Test getting circuit breaker state."""
        cb = CircuitBreaker(failure_threshold=3, timeout=5)

        state = cb.get_state()
        assert state["state"] == CircuitState.CLOSED.value
        assert state["failure_count"] == 0
        assert state["success_count"] == 0
        assert state["last_failure_time"] is None

    @pytest.mark.asyncio
    async def test_circuit_breaker_manual_reset(self):
        """Test manually resetting circuit breaker."""
        cb = CircuitBreaker(failure_threshold=2, timeout=5)

        async def failing_call():
            raise Exception("Service error")

        # Fail twice to open circuit
        for i in range(2):
            with pytest.raises(Exception):
                await cb.call(failing_call)

        assert cb.state == CircuitState.OPEN

        # Manually reset
        cb.reset()

        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0
        assert cb.success_count == 0
