"""
ABDM (Ayushman Bharat Digital Mission) integration module.

This module provides mock implementations of ABDM services including
authentication, patient data retrieval, and consent management.
"""

from .auth_service import ABDMAuthService
from .patient_service import MockPatientDataService
from .consent_service import ConsentService

# Alias for convenience
PatientService = MockPatientDataService

__all__ = [
    "ABDMAuthService",
    "MockPatientDataService",
    "PatientService",
    "ConsentService"
]
