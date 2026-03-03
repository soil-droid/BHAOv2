"""
Human-in-the-Loop (HITL) review utilities.

This module provides utilities for detecting data discrepancies and
flagging clinical documents for mandatory human review.
"""

import logging
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

from src.models.clinical_document import ClinicalDocument
from src.models.patient import Patient

logger = logging.getLogger(__name__)


class DiscrepancyType:
    """Types of data discrepancies that require human review."""
    
    MISSING_CRITICAL_DATA = "missing_critical_data"
    INCONSISTENT_DIAGNOSIS = "inconsistent_diagnosis"
    MEDICATION_CONFLICT = "medication_conflict"
    ABNORMAL_VITAL_SIGNS = "abnormal_vital_signs"
    ICD10_CODE_MISMATCH = "icd10_code_mismatch"
    TREATMENT_PLAN_INCOMPLETE = "treatment_plan_incomplete"
    TRANSCRIPTION_QUALITY = "transcription_quality"
    DATA_VALIDATION_FAILED = "data_validation_failed"


class Discrepancy:
    """
    Represents a detected data discrepancy.
    
    Attributes:
        discrepancy_type: Type of discrepancy
        severity: Severity level (high, medium, low)
        description: Human-readable description
        field: Field or section with discrepancy
        detected_at: When the discrepancy was detected
        details: Additional details about the discrepancy
    """
    
    def __init__(
        self,
        discrepancy_type: str,
        severity: str,
        description: str,
        field: str,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.discrepancy_type = discrepancy_type
        self.severity = severity
        self.description = description
        self.field = field
        self.detected_at = datetime.utcnow()
        self.details = details or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "discrepancy_type": self.discrepancy_type,
            "severity": self.severity,
            "description": self.description,
            "field": self.field,
            "detected_at": self.detected_at.isoformat(),
            "details": self.details,
        }


class ReviewFlag:
    """
    Represents a human review flag for a clinical document.
    
    Attributes:
        document_id: Clinical document ID
        patient_id: Patient ID
        flag_reason: Reason for flagging
        discrepancies: List of detected discrepancies
        priority: Review priority (urgent, high, medium, low)
        flagged_at: When the document was flagged
        reviewed_at: When the review was completed (None if pending)
        reviewer_id: ID of the reviewer (None if pending)
        review_notes: Notes from the reviewer
        review_approved: Whether the review approved the document
    """
    
    def __init__(
        self,
        document_id: str,
        patient_id: str,
        flag_reason: str,
        discrepancies: List[Discrepancy],
        priority: str = "medium",
    ):
        self.document_id = document_id
        self.patient_id = patient_id
        self.flag_reason = flag_reason
        self.discrepancies = discrepancies
        self.priority = priority
        self.flagged_at = datetime.utcnow()
        self.reviewed_at: Optional[datetime] = None
        self.reviewer_id: Optional[str] = None
        self.review_notes: Optional[str] = None
        self.review_approved: Optional[bool] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "document_id": self.document_id,
            "patient_id": self.patient_id,
            "flag_reason": self.flag_reason,
            "discrepancies": [d.to_dict() for d in self.discrepancies],
            "priority": self.priority,
            "flagged_at": self.flagged_at.isoformat(),
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "reviewer_id": self.reviewer_id,
            "review_notes": self.review_notes,
            "review_approved": self.review_approved,
        }


class HumanReviewDetector:
    """
    Detector for data discrepancies requiring human review.
    
    Analyzes clinical documents and patient data to identify
    inconsistencies, missing data, and other issues that require
    human oversight.
    """
    
    def __init__(self):
        """Initialize human review detector."""
        logger.info("Initialized Human Review Detector")
    
    def detect_discrepancies(
        self,
        clinical_doc: ClinicalDocument,
        patient: Optional[Patient] = None,
        health_records: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Discrepancy]:
        """
        Detect discrepancies in clinical document.
        
        Args:
            clinical_doc: Clinical document to analyze
            patient: Optional patient data for cross-validation
            health_records: Optional historical health records
            
        Returns:
            List of detected discrepancies
        """
        discrepancies = []
        
        # Check for missing critical data
        discrepancies.extend(self._check_missing_critical_data(clinical_doc))
        
        # Check for incomplete treatment plan
        discrepancies.extend(self._check_treatment_plan_completeness(clinical_doc))
        
        # Check for ICD-10 code consistency
        discrepancies.extend(self._check_icd10_consistency(clinical_doc))
        
        # Check transcription quality
        discrepancies.extend(self._check_transcription_quality(clinical_doc))
        
        # Check for medication conflicts (if patient data available)
        if patient and health_records:
            discrepancies.extend(
                self._check_medication_conflicts(clinical_doc, health_records)
            )
        
        # Check for diagnosis consistency with symptoms
        discrepancies.extend(self._check_diagnosis_consistency(clinical_doc))
        
        logger.info(
            f"Detected {len(discrepancies)} discrepancies in document "
            f"{clinical_doc.document_id}"
        )
        
        return discrepancies
    
    def _check_missing_critical_data(
        self, clinical_doc: ClinicalDocument
    ) -> List[Discrepancy]:
        """Check for missing critical data fields."""
        discrepancies = []
        
        # Check for empty or very short transcript
        if not clinical_doc.transcript or len(clinical_doc.transcript.strip()) < 50:
            discrepancies.append(
                Discrepancy(
                    discrepancy_type=DiscrepancyType.MISSING_CRITICAL_DATA,
                    severity="high",
                    description="Transcript is missing or too short",
                    field="transcript",
                    details={"transcript_length": len(clinical_doc.transcript or "")},
                )
            )
        
        # Check for missing symptoms
        if not clinical_doc.symptoms or len(clinical_doc.symptoms) == 0:
            discrepancies.append(
                Discrepancy(
                    discrepancy_type=DiscrepancyType.MISSING_CRITICAL_DATA,
                    severity="medium",
                    description="No symptoms documented",
                    field="symptoms",
                )
            )
        
        # Check for missing diagnosis
        if not clinical_doc.diagnosis or len(clinical_doc.diagnosis) == 0:
            discrepancies.append(
                Discrepancy(
                    discrepancy_type=DiscrepancyType.MISSING_CRITICAL_DATA,
                    severity="high",
                    description="No diagnosis documented",
                    field="diagnosis",
                )
            )
        
        # Check for missing treatment plan
        if not clinical_doc.treatment_plan or len(clinical_doc.treatment_plan.strip()) < 20:
            discrepancies.append(
                Discrepancy(
                    discrepancy_type=DiscrepancyType.MISSING_CRITICAL_DATA,
                    severity="high",
                    description="Treatment plan is missing or incomplete",
                    field="treatment_plan",
                    details={
                        "treatment_plan_length": len(clinical_doc.treatment_plan or "")
                    },
                )
            )
        
        return discrepancies
    
    def _check_treatment_plan_completeness(
        self, clinical_doc: ClinicalDocument
    ) -> List[Discrepancy]:
        """Check if treatment plan is complete and actionable."""
        discrepancies = []
        
        if not clinical_doc.treatment_plan:
            return discrepancies
        
        treatment_plan = clinical_doc.treatment_plan.lower()
        
        # Check for vague or incomplete treatment plans
        vague_indicators = [
            "to be determined",
            "tbd",
            "unclear",
            "uncertain",
            "needs further evaluation",
        ]
        
        if any(indicator in treatment_plan for indicator in vague_indicators):
            discrepancies.append(
                Discrepancy(
                    discrepancy_type=DiscrepancyType.TREATMENT_PLAN_INCOMPLETE,
                    severity="medium",
                    description="Treatment plan contains uncertain or incomplete elements",
                    field="treatment_plan",
                )
            )
        
        # Check if medications are mentioned but not in medications field
        if ("medication" in treatment_plan or "prescribe" in treatment_plan):
            if not clinical_doc.medications or len(clinical_doc.medications) == 0:
                discrepancies.append(
                    Discrepancy(
                        discrepancy_type=DiscrepancyType.TREATMENT_PLAN_INCOMPLETE,
                        severity="medium",
                        description="Medications mentioned in plan but not documented",
                        field="medications",
                    )
                )
        
        return discrepancies
    
    def _check_icd10_consistency(
        self, clinical_doc: ClinicalDocument
    ) -> List[Discrepancy]:
        """Check ICD-10 codes match diagnoses."""
        discrepancies = []
        
        # Check if diagnoses exist but no ICD-10 codes
        if clinical_doc.diagnosis and len(clinical_doc.diagnosis) > 0:
            if not clinical_doc.icd10_codes or len(clinical_doc.icd10_codes) == 0:
                discrepancies.append(
                    Discrepancy(
                        discrepancy_type=DiscrepancyType.ICD10_CODE_MISMATCH,
                        severity="medium",
                        description="Diagnoses documented but no ICD-10 codes assigned",
                        field="icd10_codes",
                        details={
                            "diagnosis_count": len(clinical_doc.diagnosis),
                            "icd10_count": 0,
                        },
                    )
                )
        
        # Check if number of ICD-10 codes significantly differs from diagnoses
        if clinical_doc.diagnosis and clinical_doc.icd10_codes:
            diagnosis_count = len(clinical_doc.diagnosis)
            icd10_count = len(clinical_doc.icd10_codes)
            
            if abs(diagnosis_count - icd10_count) > 2:
                discrepancies.append(
                    Discrepancy(
                        discrepancy_type=DiscrepancyType.ICD10_CODE_MISMATCH,
                        severity="low",
                        description="Number of ICD-10 codes differs significantly from diagnoses",
                        field="icd10_codes",
                        details={
                            "diagnosis_count": diagnosis_count,
                            "icd10_count": icd10_count,
                        },
                    )
                )
        
        return discrepancies
    
    def _check_transcription_quality(
        self, clinical_doc: ClinicalDocument
    ) -> List[Discrepancy]:
        """Check transcription quality indicators."""
        discrepancies = []
        
        if not clinical_doc.transcript:
            return discrepancies
        
        transcript = clinical_doc.transcript
        
        # Check for excessive [inaudible] or [unclear] markers
        inaudible_count = transcript.lower().count("[inaudible]")
        unclear_count = transcript.lower().count("[unclear]")
        
        if inaudible_count + unclear_count > 5:
            discrepancies.append(
                Discrepancy(
                    discrepancy_type=DiscrepancyType.TRANSCRIPTION_QUALITY,
                    severity="medium",
                    description="Transcript contains many inaudible or unclear sections",
                    field="transcript",
                    details={
                        "inaudible_count": inaudible_count,
                        "unclear_count": unclear_count,
                    },
                )
            )
        
        # Check for very short sentences (might indicate poor transcription)
        sentences = transcript.split(".")
        very_short_sentences = sum(1 for s in sentences if 0 < len(s.strip()) < 10)
        
        if very_short_sentences > len(sentences) * 0.3:  # More than 30% very short
            discrepancies.append(
                Discrepancy(
                    discrepancy_type=DiscrepancyType.TRANSCRIPTION_QUALITY,
                    severity="low",
                    description="Transcript contains many fragmented sentences",
                    field="transcript",
                    details={"short_sentence_ratio": very_short_sentences / len(sentences)},
                )
            )
        
        return discrepancies
    
    def _check_medication_conflicts(
        self,
        clinical_doc: ClinicalDocument,
        health_records: List[Dict[str, Any]],
    ) -> List[Discrepancy]:
        """Check for potential medication conflicts with history."""
        discrepancies = []
        
        if not clinical_doc.medications:
            return discrepancies
        
        # Extract historical medications from health records
        historical_meds = set()
        for record in health_records:
            if "medications" in record:
                for med in record["medications"]:
                    if isinstance(med, dict):
                        historical_meds.add(med.get("name", "").lower())
                    else:
                        historical_meds.add(str(med).lower())
        
        # Check for duplicate medications
        current_meds = set()
        for med in clinical_doc.medications:
            if isinstance(med, dict):
                med_name = med.get("name", "").lower()
            else:
                med_name = str(med).lower()
            
            if med_name in historical_meds:
                discrepancies.append(
                    Discrepancy(
                        discrepancy_type=DiscrepancyType.MEDICATION_CONFLICT,
                        severity="medium",
                        description=f"Medication '{med_name}' may duplicate existing prescription",
                        field="medications",
                        details={"medication": med_name},
                    )
                )
            
            current_meds.add(med_name)
        
        return discrepancies
    
    def _check_diagnosis_consistency(
        self, clinical_doc: ClinicalDocument
    ) -> List[Discrepancy]:
        """Check if diagnoses are consistent with symptoms."""
        discrepancies = []
        
        if not clinical_doc.symptoms or not clinical_doc.diagnosis:
            return discrepancies
        
        # Simple heuristic: if symptoms are documented but diagnosis seems unrelated
        # This is a simplified check - in production, use medical knowledge base
        
        symptoms_text = " ".join(clinical_doc.symptoms).lower()
        diagnosis_text = " ".join(clinical_doc.diagnosis).lower()
        
        # Check for common symptom-diagnosis mismatches
        # Example: respiratory symptoms but cardiovascular diagnosis
        respiratory_symptoms = ["cough", "shortness of breath", "wheezing", "chest pain"]
        cardiovascular_diagnosis = ["heart", "cardiac", "hypertension", "arrhythmia"]
        
        has_respiratory_symptoms = any(s in symptoms_text for s in respiratory_symptoms)
        has_cardiovascular_diagnosis = any(d in diagnosis_text for d in cardiovascular_diagnosis)
        
        # This is a very simplified check - real implementation would be more sophisticated
        if has_respiratory_symptoms and has_cardiovascular_diagnosis:
            # Could be valid (e.g., heart failure causing shortness of breath)
            # But flag for review to ensure it's intentional
            discrepancies.append(
                Discrepancy(
                    discrepancy_type=DiscrepancyType.INCONSISTENT_DIAGNOSIS,
                    severity="low",
                    description="Respiratory symptoms with cardiovascular diagnosis - verify correlation",
                    field="diagnosis",
                    details={
                        "symptoms": clinical_doc.symptoms,
                        "diagnosis": clinical_doc.diagnosis,
                    },
                )
            )
        
        return discrepancies
    
    def should_flag_for_review(
        self, discrepancies: List[Discrepancy]
    ) -> Tuple[bool, str]:
        """
        Determine if discrepancies warrant human review.
        
        Args:
            discrepancies: List of detected discrepancies
            
        Returns:
            Tuple of (should_flag, priority)
        """
        if not discrepancies:
            return False, "none"
        
        # Count by severity
        high_severity = sum(1 for d in discrepancies if d.severity == "high")
        medium_severity = sum(1 for d in discrepancies if d.severity == "medium")
        
        # Determine if flagging is needed and priority
        if high_severity >= 2:
            return True, "urgent"
        elif high_severity >= 1:
            return True, "high"
        elif medium_severity >= 3:
            return True, "high"
        elif medium_severity >= 1:
            return True, "medium"
        elif len(discrepancies) >= 5:
            return True, "medium"
        else:
            return True, "low"
    
    def create_review_flag(
        self,
        clinical_doc: ClinicalDocument,
        discrepancies: List[Discrepancy],
        patient: Optional[Patient] = None,
    ) -> ReviewFlag:
        """
        Create a review flag for a clinical document.
        
        Args:
            clinical_doc: Clinical document to flag
            discrepancies: Detected discrepancies
            patient: Optional patient data
            
        Returns:
            ReviewFlag instance
        """
        should_flag, priority = self.should_flag_for_review(discrepancies)
        
        if not should_flag:
            priority = "low"
        
        # Generate flag reason
        high_severity_issues = [d for d in discrepancies if d.severity == "high"]
        if high_severity_issues:
            flag_reason = f"High severity issues detected: {high_severity_issues[0].description}"
        else:
            flag_reason = f"{len(discrepancies)} data discrepancies detected requiring review"
        
        review_flag = ReviewFlag(
            document_id=clinical_doc.document_id,
            patient_id=patient.patient_id if patient else clinical_doc.patient_id,
            flag_reason=flag_reason,
            discrepancies=discrepancies,
            priority=priority,
        )
        
        logger.info(
            f"Created review flag for document {clinical_doc.document_id} "
            f"with priority {priority}"
        )
        
        return review_flag


def detect_and_flag_for_review(
    clinical_doc: ClinicalDocument,
    patient: Optional[Patient] = None,
    health_records: Optional[List[Dict[str, Any]]] = None,
) -> Optional[ReviewFlag]:
    """
    Convenience function to detect discrepancies and create review flag if needed.
    
    Args:
        clinical_doc: Clinical document to analyze
        patient: Optional patient data
        health_records: Optional historical health records
        
    Returns:
        ReviewFlag if flagging is needed, None otherwise
    """
    detector = HumanReviewDetector()
    discrepancies = detector.detect_discrepancies(clinical_doc, patient, health_records)
    
    should_flag, _ = detector.should_flag_for_review(discrepancies)
    
    if should_flag:
        return detector.create_review_flag(clinical_doc, discrepancies, patient)
    
    return None
