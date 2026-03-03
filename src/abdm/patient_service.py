"""
Mock ABDM Patient Data Service.

This module provides a mock implementation of patient discovery and
health record retrieval by ABHA_ID. In production, this would connect
to the actual ABDM Health Information Provider (HIP) APIs.

Validates: Requirements 1.2
"""

from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import uuid

from ..models.patient import Patient
from ..models.enums import LanguageCode
from ..models.clinical_document import ClinicalDocument


class MockPatientDataService:
    """
    Mock ABDM Patient Data Service.
    
    Simulates patient discovery by ABHA_ID and returns synthetic patient
    data with health records. Provides 10 mock patient profiles for testing.
    """
    
    def __init__(self):
        """Initialize mock patient data service with synthetic patient profiles."""
        self._mock_patients = self._create_mock_patients()
        self._mock_health_records = self._create_mock_health_records()
    
    def discover_patient(self, abha_id: str) -> Optional[Patient]:
        """
        Discover patient by ABHA_ID (mock implementation).
        
        Args:
            abha_id: Patient's ABHA ID in format XX-XXXX-XXXX-XXXX
            
        Returns:
            Patient object if found, None otherwise
        """
        return self._mock_patients.get(abha_id)
    
    def get_health_records(
        self,
        abha_id: str,
        consent_id: Optional[str] = None
    ) -> List[ClinicalDocument]:
        """
        Get health records for a patient (mock implementation).
        
        Args:
            abha_id: Patient's ABHA ID
            consent_id: Optional consent ID for access validation
            
        Returns:
            List of clinical documents for the patient
        """
        # In production, would validate consent_id before returning data
        return self._mock_health_records.get(abha_id, [])
    
    def get_all_patients(self) -> List[Patient]:
        """
        Get all mock patients.
        
        Returns:
            List of all mock patient profiles
        """
        return list(self._mock_patients.values())
    
    def get_patient_by_abha_id(self, abha_id: str) -> Optional[Patient]:
        """
        Get patient by ABHA_ID (alias for discover_patient).
        
        Args:
            abha_id: Patient's ABHA ID
            
        Returns:
            Patient object if found, None otherwise
        """
        return self.discover_patient(abha_id)
    
    def get_patient_by_id(self, patient_id: str) -> Optional[Patient]:
        """
        Get patient by patient ID.
        
        Args:
            patient_id: Patient's internal ID
            
        Returns:
            Patient object if found, None otherwise
        """
        for patient in self._mock_patients.values():
            if patient.patient_id == patient_id:
                return patient
        return None
    
    def _create_mock_patients(self) -> Dict[str, Patient]:
        """
        Create 10 mock patient profiles with diverse demographics.
        
        Returns:
            Dictionary mapping ABHA_ID to Patient objects
        """
        patients = [
            Patient(
                patient_id="pat_001",
                abha_id="12-3456-7890-1234",
                name="Rajesh Kumar",
                date_of_birth=datetime(1985, 6, 15),
                gender="M",
                phone="9876543210",
                email="rajesh.kumar@example.com",
                preferred_language=LanguageCode.HINDI,
                linked_care_contexts=["ctx_001", "ctx_002"]
            ),
            Patient(
                patient_id="pat_002",
                abha_id="23-4567-8901-2345",
                name="Priya Sharma",
                date_of_birth=datetime(1990, 3, 22),
                gender="F",
                phone="9876543211",
                email="priya.sharma@example.com",
                preferred_language=LanguageCode.MARATHI,
                linked_care_contexts=["ctx_003"]
            ),
            Patient(
                patient_id="pat_003",
                abha_id="34-5678-9012-3456",
                name="Arjun Patel",
                date_of_birth=datetime(1978, 11, 8),
                gender="M",
                phone="9876543212",
                email="arjun.patel@example.com",
                preferred_language=LanguageCode.GUJARATI,
                linked_care_contexts=["ctx_004", "ctx_005", "ctx_006"]
            ),
            Patient(
                patient_id="pat_004",
                abha_id="45-6789-0123-4567",
                name="Lakshmi Iyer",
                date_of_birth=datetime(1995, 7, 30),
                gender="F",
                phone="9876543213",
                email="lakshmi.iyer@example.com",
                preferred_language=LanguageCode.TAMIL,
                linked_care_contexts=["ctx_007"]
            ),
            Patient(
                patient_id="pat_005",
                abha_id="56-7890-1234-5678",
                name="Mohammed Ali",
                date_of_birth=datetime(1982, 1, 12),
                gender="M",
                phone="9876543214",
                email="mohammed.ali@example.com",
                preferred_language=LanguageCode.URDU,
                linked_care_contexts=["ctx_008", "ctx_009"]
            ),
            Patient(
                patient_id="pat_006",
                abha_id="67-8901-2345-6789",
                name="Ananya Das",
                date_of_birth=datetime(1988, 9, 5),
                gender="F",
                phone="9876543215",
                email="ananya.das@example.com",
                preferred_language=LanguageCode.BENGALI,
                linked_care_contexts=["ctx_010"]
            ),
            Patient(
                patient_id="pat_007",
                abha_id="78-9012-3456-7890",
                name="Vikram Singh",
                date_of_birth=datetime(1975, 4, 18),
                gender="M",
                phone="9876543216",
                email="vikram.singh@example.com",
                preferred_language=LanguageCode.PUNJABI,
                linked_care_contexts=["ctx_011", "ctx_012"]
            ),
            Patient(
                patient_id="pat_008",
                abha_id="89-0123-4567-8901",
                name="Kavya Reddy",
                date_of_birth=datetime(1992, 12, 25),
                gender="F",
                phone="9876543217",
                email="kavya.reddy@example.com",
                preferred_language=LanguageCode.TELUGU,
                linked_care_contexts=["ctx_013"]
            ),
            Patient(
                patient_id="pat_009",
                abha_id="90-1234-5678-9012",
                name="Amit Desai",
                date_of_birth=datetime(1980, 8, 14),
                gender="M",
                phone="9876543218",
                email="amit.desai@example.com",
                preferred_language=LanguageCode.ENGLISH,
                linked_care_contexts=["ctx_014", "ctx_015"]
            ),
            Patient(
                patient_id="pat_010",
                abha_id="01-2345-6789-0123",
                name="Meera Nair",
                date_of_birth=datetime(1987, 2, 28),
                gender="F",
                phone="9876543219",
                email="meera.nair@example.com",
                preferred_language=LanguageCode.MALAYALAM,
                linked_care_contexts=["ctx_016"]
            )
        ]
        
        return {patient.abha_id: patient for patient in patients}
    
    def _create_mock_health_records(self) -> Dict[str, List[ClinicalDocument]]:
        """
        Create mock health records for each patient.
        
        Returns:
            Dictionary mapping ABHA_ID to list of ClinicalDocument objects
        """
        records = {}
        
        # Patient 1: Rajesh Kumar - Recent respiratory infection
        records["12-3456-7890-1234"] = [
            ClinicalDocument(
                document_id="doc_001",
                patient_id="pat_001",
                session_id="sess_001",
                transcript="डॉक्टर: आपको क्या तकलीफ है? मरीज: मुझे बुखार और खांसी है।",
                speaker_segments=[
                    {"speaker": "doctor", "text": "आपको क्या तकलीफ है?", "start_time": 0.0, "end_time": 2.5},
                    {"speaker": "patient", "text": "मुझे बुखार और खांसी है", "start_time": 2.5, "end_time": 5.0}
                ],
                clinical_summary="Patient presents with fever and cough for 3 days. No other significant symptoms.",
                symptoms=["fever", "cough", "fatigue"],
                diagnosis=["Upper respiratory tract infection"],
                treatment_plan="Rest, hydration, and symptomatic treatment. Follow-up in 3 days if symptoms persist.",
                medications=[
                    {"name": "Paracetamol", "dosage": "500mg", "frequency": "Three times daily", "duration": "5 days"}
                ],
                icd10_codes=["J06.9"],
                language=LanguageCode.HINDI,
                created_at=datetime.utcnow() - timedelta(days=3),
                review_status="approved"
            )
        ]
        
        # Patient 2: Priya Sharma - Diabetes follow-up
        records["23-4567-8901-2345"] = [
            ClinicalDocument(
                document_id="doc_002",
                patient_id="pat_002",
                session_id="sess_002",
                transcript="डॉक्टर: तुमची साखर कशी आहे? रुग्ण: माझी साखर नियंत्रणात आहे.",
                speaker_segments=[
                    {"speaker": "doctor", "text": "तुमची साखर कशी आहे?", "start_time": 0.0, "end_time": 2.0},
                    {"speaker": "patient", "text": "माझी साखर नियंत्रणात आहे", "start_time": 2.0, "end_time": 4.5}
                ],
                clinical_summary="Diabetes mellitus follow-up. Blood sugar levels well controlled on current medication.",
                symptoms=[],
                diagnosis=["Type 2 Diabetes Mellitus"],
                treatment_plan="Continue current medication. Regular monitoring of blood glucose. Diet and exercise counseling.",
                medications=[
                    {"name": "Metformin", "dosage": "500mg", "frequency": "Twice daily", "duration": "Ongoing"}
                ],
                icd10_codes=["E11.9"],
                language=LanguageCode.MARATHI,
                created_at=datetime.utcnow() - timedelta(days=7),
                review_status="approved"
            )
        ]
        
        # Patient 3: Arjun Patel - Hypertension management
        records["34-5678-9012-3456"] = [
            ClinicalDocument(
                document_id="doc_003",
                patient_id="pat_003",
                session_id="sess_003",
                transcript="Doctor: How is your blood pressure? Patient: It's been high lately.",
                speaker_segments=[
                    {"speaker": "doctor", "text": "How is your blood pressure?", "start_time": 0.0, "end_time": 2.0},
                    {"speaker": "patient", "text": "It's been high lately", "start_time": 2.0, "end_time": 4.0}
                ],
                clinical_summary="Hypertension follow-up. Blood pressure elevated at 150/95 mmHg. Medication adjustment needed.",
                symptoms=["headache", "dizziness"],
                diagnosis=["Essential hypertension"],
                treatment_plan="Increase antihypertensive medication dosage. Lifestyle modifications. Follow-up in 2 weeks.",
                medications=[
                    {"name": "Amlodipine", "dosage": "10mg", "frequency": "Once daily", "duration": "Ongoing"}
                ],
                icd10_codes=["I10"],
                language=LanguageCode.ENGLISH,
                created_at=datetime.utcnow() - timedelta(days=5),
                review_status="approved"
            )
        ]
        
        # Patient 4: Lakshmi Iyer - Routine checkup
        records["45-6789-0123-4567"] = [
            ClinicalDocument(
                document_id="doc_004",
                patient_id="pat_004",
                session_id="sess_004",
                transcript="Doctor: உங்களுக்கு என்ன பிரச்சனை? Patient: எனக்கு தலைவலி இருக்கிறது.",
                speaker_segments=[
                    {"speaker": "doctor", "text": "உங்களுக்கு என்ன பிரச்சனை?", "start_time": 0.0, "end_time": 2.5},
                    {"speaker": "patient", "text": "எனக்கு தலைவலி இருக்கிறது", "start_time": 2.5, "end_time": 5.0}
                ],
                clinical_summary="Patient presents with tension headache. No neurological deficits. Stress-related.",
                symptoms=["headache", "stress"],
                diagnosis=["Tension-type headache"],
                treatment_plan="Pain management with analgesics. Stress reduction techniques. Adequate sleep and hydration.",
                medications=[
                    {"name": "Ibuprofen", "dosage": "400mg", "frequency": "As needed", "duration": "5 days"}
                ],
                icd10_codes=["G44.2"],
                language=LanguageCode.TAMIL,
                created_at=datetime.utcnow() - timedelta(days=1),
                review_status="pending"
            )
        ]
        
        # Patient 5: Mohammed Ali - Gastritis
        records["56-7890-1234-5678"] = [
            ClinicalDocument(
                document_id="doc_005",
                patient_id="pat_005",
                session_id="sess_005",
                transcript="Doctor: What brings you here today? Patient: I have stomach pain and acidity.",
                speaker_segments=[
                    {"speaker": "doctor", "text": "What brings you here today?", "start_time": 0.0, "end_time": 2.0},
                    {"speaker": "patient", "text": "I have stomach pain and acidity", "start_time": 2.0, "end_time": 4.5}
                ],
                clinical_summary="Patient presents with epigastric pain and acid reflux. Likely gastritis. Dietary modifications advised.",
                symptoms=["stomach pain", "acidity", "heartburn"],
                diagnosis=["Gastritis"],
                treatment_plan="Proton pump inhibitor therapy. Dietary modifications. Avoid spicy foods and late-night meals.",
                medications=[
                    {"name": "Omeprazole", "dosage": "20mg", "frequency": "Once daily before breakfast", "duration": "4 weeks"}
                ],
                icd10_codes=["K29.7"],
                language=LanguageCode.ENGLISH,
                created_at=datetime.utcnow() - timedelta(days=2),
                review_status="approved"
            )
        ]
        
        # Remaining patients have empty records for now
        for abha_id in ["67-8901-2345-6789", "78-9012-3456-7890", "89-0123-4567-8901", 
                        "90-1234-5678-9012", "01-2345-6789-0123"]:
            records[abha_id] = []
        
        return records
