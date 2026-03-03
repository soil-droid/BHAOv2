"""
Performance metrics tracking for monitoring and analytics.

Tracks API response times, Bedrock invocation latency, and other performance metrics.
"""

import logging
import time
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Dict, Optional

from src.storage.dynamodb_service import DynamoDBService

logger = logging.getLogger(__name__)


class MetricsTracker:
    """
    Performance metrics tracker.

    Tracks and stores performance metrics including:
    - API response times
    - Bedrock invocation latency
    - External service call durations
    - Error rates
    - Request counts
    """

    def __init__(self, dynamodb_service: Optional[DynamoDBService] = None):
        """
        Initialize metrics tracker.

        Args:
            dynamodb_service: DynamoDB service for storing metrics
        """
        self.dynamodb_service = dynamodb_service
        self.metrics_table = "bhao_metrics"

    async def track_api_request(
        self,
        endpoint: str,
        method: str,
        status_code: int,
        duration_ms: float,
        request_id: Optional[str] = None,
        user_id: Optional[str] = None,
        error_code: Optional[str] = None,
    ):
        """
        Track API request metrics.

        Args:
            endpoint: API endpoint path
            method: HTTP method
            status_code: HTTP status code
            duration_ms: Request duration in milliseconds
            request_id: Request ID for tracking
            user_id: User ID if authenticated
            error_code: Error code if request failed
        """
        metric = {
            "metric_id": f"api_{request_id or int(time.time() * 1000)}",
            "metric_type": "api_request",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "endpoint": endpoint,
            "method": method,
            "status_code": status_code,
            "duration_ms": duration_ms,
            "request_id": request_id,
            "user_id": user_id,
            "error_code": error_code,
            "success": status_code < 400,
        }

        await self._store_metric(metric)

        logger.info(
            f"API metric: {method} {endpoint} - {status_code} - {duration_ms:.2f}ms"
        )

    async def track_bedrock_invocation(
        self,
        model_id: str,
        duration_ms: float,
        input_tokens: int,
        output_tokens: int,
        total_tokens: int,
        success: bool,
        request_id: Optional[str] = None,
        error_code: Optional[str] = None,
    ):
        """
        Track Bedrock model invocation metrics.

        Args:
            model_id: Bedrock model ID
            duration_ms: Invocation duration in milliseconds
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            total_tokens: Total tokens used
            success: Whether invocation succeeded
            request_id: Request ID for tracking
            error_code: Error code if invocation failed
        """
        metric = {
            "metric_id": f"bedrock_{request_id or int(time.time() * 1000)}",
            "metric_type": "bedrock_invocation",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "model_id": model_id,
            "duration_ms": duration_ms,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "success": success,
            "request_id": request_id,
            "error_code": error_code,
        }

        await self._store_metric(metric)

        logger.info(
            f"Bedrock metric: {model_id} - {duration_ms:.2f}ms - "
            f"{total_tokens} tokens - {'success' if success else 'failed'}"
        )

    async def track_external_service_call(
        self,
        service_name: str,
        operation: str,
        duration_ms: float,
        success: bool,
        request_id: Optional[str] = None,
        error_code: Optional[str] = None,
    ):
        """
        Track external service call metrics.

        Args:
            service_name: Name of external service (ABDM, insurance, etc.)
            operation: Operation performed
            duration_ms: Call duration in milliseconds
            success: Whether call succeeded
            request_id: Request ID for tracking
            error_code: Error code if call failed
        """
        metric = {
            "metric_id": f"service_{request_id or int(time.time() * 1000)}",
            "metric_type": "external_service",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "service_name": service_name,
            "operation": operation,
            "duration_ms": duration_ms,
            "success": success,
            "request_id": request_id,
            "error_code": error_code,
        }

        await self._store_metric(metric)

        logger.info(
            f"Service metric: {service_name}.{operation} - {duration_ms:.2f}ms - "
            f"{'success' if success else 'failed'}"
        )

    async def track_workflow_execution(
        self,
        workflow_type: str,
        workflow_id: str,
        duration_ms: float,
        success: bool,
        steps_completed: int,
        error_code: Optional[str] = None,
    ):
        """
        Track workflow execution metrics.

        Args:
            workflow_type: Type of workflow
            workflow_id: Workflow ID
            duration_ms: Execution duration in milliseconds
            success: Whether workflow succeeded
            steps_completed: Number of steps completed
            error_code: Error code if workflow failed
        """
        metric = {
            "metric_id": f"workflow_{workflow_id}",
            "metric_type": "workflow_execution",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "workflow_type": workflow_type,
            "workflow_id": workflow_id,
            "duration_ms": duration_ms,
            "success": success,
            "steps_completed": steps_completed,
            "error_code": error_code,
        }

        await self._store_metric(metric)

        logger.info(
            f"Workflow metric: {workflow_type} - {duration_ms:.2f}ms - "
            f"{steps_completed} steps - {'success' if success else 'failed'}"
        )

    async def _store_metric(self, metric: Dict[str, Any]):
        """
        Store metric in DynamoDB.

        Args:
            metric: Metric data to store
        """
        if not self.dynamodb_service:
            logger.debug("DynamoDB service not configured, skipping metric storage")
            return

        try:
            await self.dynamodb_service.put_item(self.metrics_table, metric)
        except Exception as e:
            logger.error(f"Failed to store metric: {str(e)}")
            # Don't raise - metrics storage failure shouldn't break the application

    async def get_metrics_summary(
        self,
        metric_type: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        limit: int = 100,
    ) -> Dict[str, Any]:
        """
        Get metrics summary.

        Args:
            metric_type: Filter by metric type
            start_time: Start time (ISO format)
            end_time: End time (ISO format)
            limit: Maximum number of metrics to retrieve

        Returns:
            Dict with metrics summary and statistics
        """
        if not self.dynamodb_service:
            return {"error": "DynamoDB service not configured"}

        try:
            # Query metrics from DynamoDB
            # Note: This is a simplified implementation
            # In production, you'd use DynamoDB queries with indexes
            metrics = []

            # Calculate statistics
            total_count = len(metrics)
            success_count = sum(1 for m in metrics if m.get("success", False))
            failure_count = total_count - success_count

            durations = [m.get("duration_ms", 0) for m in metrics if "duration_ms" in m]
            avg_duration = sum(durations) / len(durations) if durations else 0
            max_duration = max(durations) if durations else 0
            min_duration = min(durations) if durations else 0

            return {
                "total_count": total_count,
                "success_count": success_count,
                "failure_count": failure_count,
                "success_rate": success_count / total_count if total_count > 0 else 0,
                "avg_duration_ms": avg_duration,
                "max_duration_ms": max_duration,
                "min_duration_ms": min_duration,
                "metrics": metrics[:limit],
            }

        except Exception as e:
            logger.error(f"Failed to get metrics summary: {str(e)}")
            return {"error": str(e)}


@asynccontextmanager
async def track_duration(
    tracker: MetricsTracker,
    metric_type: str,
    **kwargs,
):
    """
    Context manager for tracking operation duration.

    Usage:
        async with track_duration(tracker, "api_request", endpoint="/patients"):
            # Your code here
            pass

    Args:
        tracker: MetricsTracker instance
        metric_type: Type of metric to track
        **kwargs: Additional metric attributes
    """
    start_time = time.time()
    success = True
    error_code = None

    try:
        yield
    except Exception as e:
        success = False
        error_code = type(e).__name__
        raise
    finally:
        duration_ms = (time.time() - start_time) * 1000

        # Track based on metric type
        if metric_type == "api_request":
            await tracker.track_api_request(
                duration_ms=duration_ms,
                status_code=kwargs.get("status_code", 500 if not success else 200),
                error_code=error_code,
                **{k: v for k, v in kwargs.items() if k != "status_code"},
            )
        elif metric_type == "bedrock_invocation":
            await tracker.track_bedrock_invocation(
                duration_ms=duration_ms,
                success=success,
                error_code=error_code,
                **kwargs,
            )
        elif metric_type == "external_service":
            await tracker.track_external_service_call(
                duration_ms=duration_ms,
                success=success,
                error_code=error_code,
                **kwargs,
            )
        elif metric_type == "workflow_execution":
            await tracker.track_workflow_execution(
                duration_ms=duration_ms,
                success=success,
                error_code=error_code,
                **kwargs,
            )
