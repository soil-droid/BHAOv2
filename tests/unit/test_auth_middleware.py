"""
Unit tests for authentication middleware

Tests Requirements: 5.1 - Authentication and authorization
"""

import os
import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from starlette.requests import Request
from src.security.auth_middleware import (
    APIKeyValidator,
    AuthenticationMiddleware,
    AuthenticationError,
    AuthorizationError,
    verify_api_key,
    require_role,
    require_permission,
    get_current_user,
    reset_api_key_validator,
)


class TestAPIKeyValidator:
    """Test API key validation"""
    
    @pytest.fixture
    def validator(self, monkeypatch):
        """Create validator with test keys"""
        monkeypatch.setenv('ADMIN_API_KEY', 'test-admin-key')
        monkeypatch.setenv('API_KEY_DOCTOR', 'test-doctor-key:doctor:dr_test')
        monkeypatch.setenv('API_KEY_STAFF', 'test-staff-key:staff:staff_test')
        return APIKeyValidator()
    
    def test_validate_admin_key(self, validator):
        """Test admin key validation"""
        user = validator.validate_api_key('test-admin-key')
        
        assert user['role'] == 'admin'
        assert user['user_id'] == 'admin'
    
    def test_validate_doctor_key(self, validator):
        """Test doctor key validation"""
        user = validator.validate_api_key('test-doctor-key')
        
        assert user['role'] == 'doctor'
        assert user['user_id'] == 'dr_test'
    
    def test_validate_staff_key(self, validator):
        """Test staff key validation"""
        user = validator.validate_api_key('test-staff-key')
        
        assert user['role'] == 'staff'
        assert user['user_id'] == 'staff_test'
    
    def test_invalid_key_raises_error(self, validator):
        """Test invalid key raises authentication error"""
        with pytest.raises(AuthenticationError):
            validator.validate_api_key('invalid-key')
    
    def test_empty_key_raises_error(self, validator):
        """Test empty key raises authentication error"""
        with pytest.raises(AuthenticationError):
            validator.validate_api_key('')
    
    def test_none_key_raises_error(self, validator):
        """Test None key raises authentication error"""
        with pytest.raises(AuthenticationError):
            validator.validate_api_key(None)
    
    def test_admin_has_all_permissions(self, validator):
        """Test admin role has all permissions"""
        user = validator.validate_api_key('test-admin-key')
        
        assert validator.check_permission(user, 'read')
        assert validator.check_permission(user, 'write')
        assert validator.check_permission(user, 'delete')
        assert validator.check_permission(user, 'manage')
    
    def test_doctor_has_read_write_permissions(self, validator):
        """Test doctor role has read and write permissions"""
        user = validator.validate_api_key('test-doctor-key')
        
        assert validator.check_permission(user, 'read')
        assert validator.check_permission(user, 'write')
        assert not validator.check_permission(user, 'delete')
        assert not validator.check_permission(user, 'manage')
    
    def test_staff_has_read_only_permission(self, validator):
        """Test staff role has read-only permission"""
        user = validator.validate_api_key('test-staff-key')
        
        assert validator.check_permission(user, 'read')
        assert not validator.check_permission(user, 'write')
        assert not validator.check_permission(user, 'delete')
        assert not validator.check_permission(user, 'manage')
    
    def test_require_permission_success(self, validator):
        """Test require_permission allows access with correct permission"""
        user = validator.validate_api_key('test-admin-key')
        
        # Should not raise error
        validator.require_permission(user, 'write')
    
    def test_require_permission_failure(self, validator):
        """Test require_permission denies access without permission"""
        user = validator.validate_api_key('test-staff-key')
        
        with pytest.raises(AuthorizationError):
            validator.require_permission(user, 'write')


class TestAuthenticationMiddleware:
    """Test authentication middleware"""
    
    @pytest.fixture
    def app(self, monkeypatch):
        """Create test FastAPI app with authentication middleware"""
        monkeypatch.setenv('ADMIN_API_KEY', 'test-admin-key')
        reset_api_key_validator()  # Reset validator to pick up new env vars
        
        app = FastAPI()
        app.add_middleware(
            AuthenticationMiddleware,
            public_paths=["/", "/health", "/docs"]
        )
        
        @app.get("/")
        async def root():
            return {"message": "public"}
        
        @app.get("/health")
        async def health():
            return {"status": "healthy"}
        
        @app.get("/protected")
        async def protected(request: Request):
            user = get_current_user(request)
            return {"user_id": user["user_id"]}
        
        return app
    
    @pytest.fixture
    def client(self, app):
        """Create test client"""
        return TestClient(app)
    
    def test_public_endpoint_no_auth(self, client):
        """Test public endpoint accessible without authentication"""
        response = client.get("/")
        
        assert response.status_code == 200
        assert response.json() == {"message": "public"}
    
    def test_health_endpoint_no_auth(self, client):
        """Test health endpoint accessible without authentication"""
        response = client.get("/health")
        
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}
    
    def test_protected_endpoint_without_key(self, client):
        """Test protected endpoint requires authentication"""
        response = client.get("/protected")
        
        assert response.status_code == 401
        assert "API key is required" in response.json()["detail"]
    
    def test_protected_endpoint_with_valid_key(self, client):
        """Test protected endpoint accessible with valid key"""
        response = client.get(
            "/protected",
            headers={"X-API-Key": "test-admin-key"}
        )
        
        assert response.status_code == 200
        assert response.json()["user_id"] == "admin"
    
    def test_protected_endpoint_with_invalid_key(self, client):
        """Test protected endpoint rejects invalid key"""
        response = client.get(
            "/protected",
            headers={"X-API-Key": "invalid-key"}
        )
        
        assert response.status_code == 401


class TestFastAPIDependencies:
    """Test FastAPI dependency functions"""
    
    @pytest.fixture
    def app(self, monkeypatch):
        """Create test app with dependency-based auth"""
        monkeypatch.setenv('ADMIN_API_KEY', 'test-admin-key')
        monkeypatch.setenv('API_KEY_DOCTOR', 'test-doctor-key:doctor:dr_test')
        monkeypatch.setenv('API_KEY_STAFF', 'test-staff-key:staff:staff_test')
        reset_api_key_validator()  # Reset validator to pick up new env vars
        
        app = FastAPI()
        
        @app.get("/verify")
        async def verify_endpoint(user: dict = Depends(verify_api_key)):
            return {"user_id": user["user_id"], "role": user["role"]}
        
        @app.get("/admin-only")
        async def admin_endpoint(user: dict = Depends(require_role(["admin"]))):
            return {"message": "admin access"}
        
        @app.get("/write-access")
        async def write_endpoint(user: dict = Depends(require_permission("write"))):
            return {"message": "write access granted"}
        
        return app
    
    @pytest.fixture
    def client(self, app):
        """Create test client"""
        return TestClient(app)
    
    def test_verify_api_key_dependency(self, client):
        """Test verify_api_key dependency"""
        response = client.get(
            "/verify",
            headers={"X-API-Key": "test-doctor-key"}
        )
        
        assert response.status_code == 200
        assert response.json()["user_id"] == "dr_test"
        assert response.json()["role"] == "doctor"
    
    def test_require_role_success(self, client):
        """Test require_role allows access for correct role"""
        response = client.get(
            "/admin-only",
            headers={"X-API-Key": "test-admin-key"}
        )
        
        assert response.status_code == 200
        assert response.json()["message"] == "admin access"
    
    def test_require_role_failure(self, client):
        """Test require_role denies access for incorrect role"""
        response = client.get(
            "/admin-only",
            headers={"X-API-Key": "test-doctor-key"}
        )
        
        assert response.status_code == 403
    
    def test_require_permission_success(self, client):
        """Test require_permission allows access with permission"""
        response = client.get(
            "/write-access",
            headers={"X-API-Key": "test-doctor-key"}
        )
        
        assert response.status_code == 200
        assert response.json()["message"] == "write access granted"
    
    def test_require_permission_failure(self, client):
        """Test require_permission denies access without permission"""
        response = client.get(
            "/write-access",
            headers={"X-API-Key": "test-staff-key"}
        )
        
        assert response.status_code == 403


class TestGetCurrentUser:
    """Test get_current_user helper"""
    
    def test_get_current_user_success(self):
        """Test getting current user from request state"""
        from starlette.requests import Request
        from starlette.datastructures import Headers
        
        # Create mock request with user in state
        scope = {
            "type": "http",
            "method": "GET",
            "path": "/test",
            "headers": [],
        }
        request = Request(scope)
        request.state.user = {"user_id": "test_user", "role": "doctor"}
        
        user = get_current_user(request)
        
        assert user["user_id"] == "test_user"
        assert user["role"] == "doctor"
    
    def test_get_current_user_not_authenticated(self):
        """Test get_current_user raises error when not authenticated"""
        from starlette.requests import Request
        
        scope = {
            "type": "http",
            "method": "GET",
            "path": "/test",
            "headers": [],
        }
        request = Request(scope)
        
        with pytest.raises(AuthenticationError):
            get_current_user(request)
