"""
Authentication Middleware

Provides API key authentication and authorization for FastAPI endpoints.
Implements simple token-based authentication for prototype.

Requirements: 5.1 - Authentication and authorization
"""

import os
from typing import Optional, List
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse


# API Key header configuration
API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


class AuthenticationError(HTTPException):
    """Custom exception for authentication failures"""
    
    def __init__(self, detail: str = "Invalid or missing API key"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "ApiKey"},
        )


class AuthorizationError(HTTPException):
    """Custom exception for authorization failures"""
    
    def __init__(self, detail: str = "Insufficient permissions"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
        )


class APIKeyValidator:
    """
    Validates API keys against configured valid keys
    
    In production, this should integrate with AWS Cognito or similar service.
    """
    
    def __init__(self):
        # Load valid API keys from environment
        self.valid_keys = self._load_api_keys()
        
        # Define role-based permissions
        self.role_permissions = {
            "admin": ["read", "write", "delete", "manage"],
            "doctor": ["read", "write"],
            "staff": ["read"],
            "system": ["read", "write", "manage"],
        }
    
    def _load_api_keys(self) -> dict[str, dict]:
        """
        Load API keys from environment variables
        
        Returns:
            Dictionary mapping API keys to their metadata (role, user_id, etc.)
        """
        # For prototype: Load from environment variables
        # Format: API_KEY_<NAME>=key:role:user_id
        api_keys = {}
        
        # Default admin key for development
        admin_key = os.getenv('ADMIN_API_KEY', 'dev-admin-key-12345')
        api_keys[admin_key] = {
            "role": "admin",
            "user_id": "admin",
            "name": "Admin User"
        }
        
        # Load additional keys from environment
        for key, value in os.environ.items():
            if key.startswith('API_KEY_'):
                try:
                    parts = value.split(':')
                    if len(parts) >= 2:
                        api_key, role = parts[0], parts[1]
                        user_id = parts[2] if len(parts) > 2 else key.replace('API_KEY_', '').lower()
                        api_keys[api_key] = {
                            "role": role,
                            "user_id": user_id,
                            "name": key.replace('API_KEY_', '').replace('_', ' ').title()
                        }
                except Exception:
                    continue
        
        return api_keys
    
    def validate_api_key(self, api_key: str) -> dict:
        """
        Validate API key and return associated metadata
        
        Args:
            api_key: API key to validate
        
        Returns:
            Dictionary with user metadata (role, user_id, name)
        
        Raises:
            AuthenticationError: If API key is invalid
        """
        if not api_key:
            raise AuthenticationError("API key is required")
        
        if api_key not in self.valid_keys:
            raise AuthenticationError("Invalid API key")
        
        return self.valid_keys[api_key]
    
    def check_permission(self, user_metadata: dict, required_permission: str) -> bool:
        """
        Check if user has required permission
        
        Args:
            user_metadata: User metadata from validate_api_key
            required_permission: Permission to check (read, write, delete, manage)
        
        Returns:
            True if user has permission
        """
        role = user_metadata.get("role", "")
        permissions = self.role_permissions.get(role, [])
        return required_permission in permissions
    
    def require_permission(self, user_metadata: dict, required_permission: str):
        """
        Require user to have specific permission
        
        Args:
            user_metadata: User metadata from validate_api_key
            required_permission: Permission to check
        
        Raises:
            AuthorizationError: If user lacks required permission
        """
        if not self.check_permission(user_metadata, required_permission):
            raise AuthorizationError(
                f"Role '{user_metadata.get('role')}' does not have '{required_permission}' permission"
            )


# Global validator instance
_validator = None


def get_api_key_validator() -> APIKeyValidator:
    """Get shared API key validator instance"""
    global _validator
    if _validator is None:
        _validator = APIKeyValidator()
    return _validator


def reset_api_key_validator():
    """Reset the global validator instance (useful for testing)"""
    global _validator
    _validator = None


async def verify_api_key(api_key: str = Security(API_KEY_HEADER)) -> dict:
    """
    FastAPI dependency for API key verification
    
    Args:
        api_key: API key from request header
    
    Returns:
        User metadata dictionary
    
    Raises:
        AuthenticationError: If API key is invalid
    
    Example:
        @app.get("/protected")
        async def protected_endpoint(user: dict = Depends(verify_api_key)):
            return {"user": user["user_id"]}
    """
    validator = get_api_key_validator()
    return validator.validate_api_key(api_key)


def require_role(required_roles: List[str]):
    """
    FastAPI dependency factory for role-based access control
    
    Args:
        required_roles: List of roles that can access the endpoint
    
    Returns:
        Dependency function that validates user role
    
    Example:
        @app.get("/admin")
        async def admin_endpoint(user: dict = Depends(require_role(["admin"]))):
            return {"message": "Admin access granted"}
    """
    async def role_checker(user: dict = Security(verify_api_key)) -> dict:
        if user.get("role") not in required_roles:
            raise AuthorizationError(
                f"Access denied. Required roles: {', '.join(required_roles)}"
            )
        return user
    
    return role_checker


def require_permission(required_permission: str):
    """
    FastAPI dependency factory for permission-based access control
    
    Args:
        required_permission: Permission required (read, write, delete, manage)
    
    Returns:
        Dependency function that validates user permission
    
    Example:
        @app.post("/patients")
        async def create_patient(
            patient: Patient,
            user: dict = Depends(require_permission("write"))
        ):
            return {"message": "Patient created"}
    """
    async def permission_checker(user: dict = Security(verify_api_key)) -> dict:
        validator = get_api_key_validator()
        validator.require_permission(user, required_permission)
        return user
    
    return permission_checker


class AuthenticationMiddleware(BaseHTTPMiddleware):
    """
    Middleware for global authentication enforcement
    
    Applies authentication to all endpoints except those in public_paths.
    """
    
    def __init__(self, app, public_paths: Optional[List[str]] = None):
        """
        Initialize authentication middleware
        
        Args:
            app: FastAPI application
            public_paths: List of paths that don't require authentication
        """
        super().__init__(app)
        self.public_paths = public_paths or [
            "/",
            "/health",
            "/docs",
            "/redoc",
            "/openapi.json",
        ]
        self.validator = get_api_key_validator()
    
    async def dispatch(self, request: Request, call_next) -> Response:
        """
        Process request and enforce authentication
        
        Args:
            request: Incoming request
            call_next: Next middleware/handler
        
        Returns:
            Response from handler or error response
        """
        # Skip authentication for public paths
        if request.url.path in self.public_paths:
            return await call_next(request)
        
        # Extract API key from header
        api_key = request.headers.get("X-API-Key")
        
        if not api_key:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "API key is required"},
                headers={"WWW-Authenticate": "ApiKey"},
            )
        
        # Validate API key
        try:
            user_metadata = self.validator.validate_api_key(api_key)
            # Add user metadata to request state for access in handlers
            request.state.user = user_metadata
        except AuthenticationError as e:
            return JSONResponse(
                status_code=e.status_code,
                content={"detail": e.detail},
                headers=e.headers,
            )
        
        # Continue to next handler
        response = await call_next(request)
        return response


def get_current_user(request: Request) -> dict:
    """
    Get current authenticated user from request state
    
    Args:
        request: FastAPI request object
    
    Returns:
        User metadata dictionary
    
    Example:
        @app.get("/me")
        async def get_me(request: Request):
            user = get_current_user(request)
            return {"user_id": user["user_id"], "role": user["role"]}
    """
    if not hasattr(request.state, "user"):
        raise AuthenticationError("User not authenticated")
    return request.state.user
