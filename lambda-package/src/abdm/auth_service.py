"""
Mock ABDM Authentication Service.

This module provides a mock implementation of ABDM authentication
for M1, M2, and M3 milestones. In production, this would connect to
the actual ABDM Sandbox APIs.

Validates: Requirements 1.1
"""

from datetime import datetime, timedelta
from typing import Optional, Dict
import uuid

from ..models.abdm_session import ABDMSession


class ABDMAuthService:
    """
    Mock ABDM Authentication Service.
    
    Simulates authentication with ABDM Sandbox for M1, M2, M3 milestones.
    Returns mock session tokens with appropriate scopes for each milestone.
    
    Milestone Scopes:
    - M1: Basic authentication and patient discovery
    - M2: Health Information Provider (HIP) capabilities
    - M3: Health Information User (HIU) capabilities
    """
    
    # Mock ABDM Sandbox endpoints (not actually called in mock)
    SANDBOX_BASE_URL = "https://dev.abdm.gov.in"
    
    # Milestone-specific scopes
    MILESTONE_SCOPES = {
        "M1": ["patient_discovery", "care_context_link"],
        "M2": ["patient_discovery", "care_context_link", "health_info_provide", "hip_services"],
        "M3": ["patient_discovery", "care_context_link", "health_info_provide", "hip_services", 
               "health_info_request", "hiu_services", "consent_request"]
    }
    
    def __init__(self):
        """Initialize mock ABDM authentication service."""
        self._session_cache: Dict[str, ABDMSession] = {}
    
    def authenticate(
        self,
        client_id: str,
        client_secret: str,
        milestone: str
    ) -> ABDMSession:
        """
        Authenticate with ABDM services (mock implementation).
        
        Args:
            client_id: ABDM client ID
            client_secret: ABDM client secret
            milestone: Milestone level (M1, M2, or M3)
            
        Returns:
            ABDMSession with mock authentication token
            
        Raises:
            ValueError: If milestone is invalid or credentials are empty
        """
        # Validate milestone
        if milestone not in ["M1", "M2", "M3"]:
            raise ValueError(
                f"Invalid milestone: {milestone}. Must be M1, M2, or M3"
            )
        
        # Validate credentials
        if not client_id or len(client_id) < 10:
            raise ValueError(
                "Invalid client_id: must be at least 10 characters"
            )
        
        if not client_secret or len(client_secret) < 20:
            raise ValueError(
                "Invalid client_secret: must be at least 20 characters"
            )
        
        # Generate mock session
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        access_token = f"abdm_token_{milestone}_{uuid.uuid4().hex}"
        refresh_token = f"refresh_{milestone}_{uuid.uuid4().hex}"
        
        # Token expires in 1 hour
        expires_at = datetime.utcnow() + timedelta(hours=1)
        
        # Get scopes for milestone
        scopes = self.MILESTONE_SCOPES[milestone]
        
        session = ABDMSession(
            session_id=session_id,
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="Bearer",
            expires_at=expires_at,
            milestone=milestone,
            scopes=scopes
        )
        
        # Cache the session
        cache_key = f"{client_id}:{milestone}"
        self._session_cache[cache_key] = session
        
        return session
    
    def refresh_token(
        self,
        refresh_token: str,
        milestone: str
    ) -> ABDMSession:
        """
        Refresh an expired authentication token (mock implementation).
        
        Args:
            refresh_token: Refresh token from previous authentication
            milestone: Milestone level (M1, M2, or M3)
            
        Returns:
            New ABDMSession with refreshed token
            
        Raises:
            ValueError: If milestone is invalid or refresh token is invalid
        """
        # Validate milestone
        if milestone not in ["M1", "M2", "M3"]:
            raise ValueError(
                f"Invalid milestone: {milestone}. Must be M1, M2, or M3"
            )
        
        # Validate refresh token format
        if not refresh_token or not refresh_token.startswith(f"refresh_{milestone}_"):
            raise ValueError(
                "Invalid refresh token format"
            )
        
        # Generate new session
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        access_token = f"abdm_token_{milestone}_{uuid.uuid4().hex}"
        new_refresh_token = f"refresh_{milestone}_{uuid.uuid4().hex}"
        
        # Token expires in 1 hour
        expires_at = datetime.utcnow() + timedelta(hours=1)
        
        # Get scopes for milestone
        scopes = self.MILESTONE_SCOPES[milestone]
        
        session = ABDMSession(
            session_id=session_id,
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="Bearer",
            expires_at=expires_at,
            milestone=milestone,
            scopes=scopes
        )
        
        return session
    
    def get_cached_session(
        self,
        client_id: str,
        milestone: str
    ) -> Optional[ABDMSession]:
        """
        Get cached authentication session if still valid.
        
        Args:
            client_id: ABDM client ID
            milestone: Milestone level (M1, M2, or M3)
            
        Returns:
            Cached session if valid, None otherwise
        """
        cache_key = f"{client_id}:{milestone}"
        session = self._session_cache.get(cache_key)
        
        if session and session.is_valid():
            return session
        
        return None
    
    def validate_token(
        self,
        access_token: str,
        milestone: str
    ) -> bool:
        """
        Validate an access token format (mock implementation).
        
        Args:
            access_token: Access token to validate
            milestone: Expected milestone level
            
        Returns:
            True if token format is valid, False otherwise
        """
        if not access_token:
            return False
        
        # Check token format
        expected_prefix = f"abdm_token_{milestone}_"
        return access_token.startswith(expected_prefix)
    
    def invalidate_session(
        self,
        client_id: str,
        milestone: str
    ) -> None:
        """
        Invalidate cached session.
        
        Args:
            client_id: ABDM client ID
            milestone: Milestone level
        """
        cache_key = f"{client_id}:{milestone}"
        if cache_key in self._session_cache:
            del self._session_cache[cache_key]
