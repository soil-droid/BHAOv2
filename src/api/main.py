"""
FastAPI application entry point.

This module initializes the FastAPI application with all routes, middleware,
and configuration.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api.exceptions import (
    BHAOException,
    bhao_exception_handler,
    general_exception_handler,
    http_exception_handler,
)
from src.api.middleware import RequestIDMiddleware, TimingMiddleware
from src.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager.
    
    Handles startup and shutdown events.
    """
    # Startup
    print(f"Starting {settings.app_name} v{settings.app_version}")
    print(f"Environment: {settings.environment}")
    print(f"API Prefix: {settings.api_prefix}")
    print(f"CORS Origins: {settings.cors_origins}")
    
    yield
    
    # Shutdown
    print("Shutting down application")


# Initialize FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="BharatHealth Agentic Orchestrator - Healthcare automation system for ABDM integration",
    docs_url=f"{settings.api_prefix}/docs",
    redoc_url=f"{settings.api_prefix}/redoc",
    openapi_url=f"{settings.api_prefix}/openapi.json",
    lifespan=lifespan,
)

# Configure CORS
# Support for production Amplify domains and local development
cors_kwargs = {
    "allow_credentials": True,
    "allow_methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    "allow_headers": [
        "Content-Type",
        "Authorization",
        "X-Request-ID",
        "X-API-Key",
        "Accept",
        "Accept-Language",
        "Origin",
    ],
    "expose_headers": ["X-Request-ID", "X-Response-Time"],
    "max_age": 3600,  # Cache preflight requests for 1 hour
}

# Use regex pattern if provided (for Amplify domains), otherwise use explicit origins
if settings.cors_allow_origin_regex:
    cors_kwargs["allow_origin_regex"] = settings.cors_allow_origin_regex
else:
    cors_kwargs["allow_origins"] = settings.cors_origins

app.add_middleware(CORSMiddleware, **cors_kwargs)

# Add custom middleware
app.add_middleware(RequestIDMiddleware)
app.add_middleware(TimingMiddleware)

# Register exception handlers
app.add_exception_handler(BHAOException, bhao_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

# Import and register routers
from src.api.routers import compliance, consultations, patients, prior_authorizations

app.include_router(consultations.router, prefix=settings.api_prefix)
app.include_router(patients.router, prefix=settings.api_prefix)
app.include_router(prior_authorizations.router, prefix=settings.api_prefix)
app.include_router(compliance.router, prefix=settings.api_prefix)


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "environment": settings.environment,
    }


@app.get("/health")
async def health_check() -> JSONResponse:
    """
    Basic health check endpoint.
    
    Returns 200 if the service is running.
    Use this for basic liveness probes.
    """
    return JSONResponse(
        status_code=200,
        content={
            "status": "healthy",
            "service": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
        },
    )


@app.get("/ready")
async def readiness_check() -> JSONResponse:
    """
    Readiness check endpoint with dependency validation.
    
    Checks if the service is ready to accept traffic by validating:
    - AWS service connectivity (DynamoDB, S3, Bedrock)
    - Database connectivity
    - Configuration validity
    
    Returns 200 if ready, 503 if not ready.
    Use this for readiness probes in load balancers.
    """
    from src.api.health import perform_full_health_check
    
    health_status = await perform_full_health_check()
    
    if health_status["status"] == "ready":
        return JSONResponse(status_code=200, content=health_status)
    else:
        return JSONResponse(status_code=503, content=health_status)


@app.get(f"{settings.api_prefix}/")
async def api_root() -> dict[str, str]:
    """API root endpoint."""
    return {
        "message": "BharatHealth Agentic Orchestrator API",
        "version": settings.app_version,
        "docs": f"{settings.api_prefix}/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
