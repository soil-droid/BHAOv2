"""
FHIR R4 Mapper for BharatHealth Agentic Orchestrator.

This module provides mapping between internal data models and FHIR R4 resources
for ABDM ecosystem integration.
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
from uuid import uuid4

from fhir.resources.bundle import Bundle, BundleEntry
from fhir.resources.patient import Patient as FHIRPatient
from fhir.resources.composition import Composition, CompositionSection
from fhir.resources.observation import Observation
from fhir.resources.condition import Condition
from fhir.resources.careplan import CarePlan
from fhir.resources.medicationrequest import MedicationRequest
from fhir.resources.identifier import Identifier
from fhir.resources.codeableconcept import CodeableConcept
from fhir.resources.codeablereference import CodeableReference
from fhir.resources.coding import Coding
from fhir.resources.reference import Reference
from fhir.resources.humanname import HumanName
from fhir.resources.narrative import Narrative

from ..models.clinical_document import ClinicalDocument
from ..models.patient import Patient


class FHIRMapper:
    """
    Map between internal models and FHIR R4 resources.
    
    Provides bidirectional conversion between BharatHealth internal data models
    and FHIR R4 bundles for ABDM health information exchange.
    """
    
    def _format_fhir_datetime(self, dt: datetime) -> str:
        """
        Format datetime for FHIR compliance.
        
        FHIR requires ISO 8601 format with timezone and no microseconds.
        
        Args:
            dt: Datetime object to format
            
        Returns:
            FHIR-compliant datetime string
        """
        from datetime import timezone
        
        if hasattr(dt, 'replace'):
            # Remove microseconds
            date_obj = dt.replace(microsecond=0)
            # If naive datetime, make it timezone-aware (assume UTC)
            if date_obj.tzinfo is None:
                date_obj = date_obj.replace(tzinfo=timezone.utc)
            return date_obj.isoformat()
        return str(dt)
    
    def to_fhir_bundle(
        self,
        clinical_doc: ClinicalDocument,
        patient: Patient
    ) -> Bundle:
        """
        Convert clinical document and patient to FHIR R4 bundle.
        
        Args:
            clinical_doc: Internal clinical document model
            patient: Internal patient model
            
        Returns:
            FHIR R4 Bundle containing all clinical resources
        """
        from datetime import timezone
        bundle_id = f"bundle-{uuid4()}"
        
        # Create FHIR Patient resource
        fhir_patient = self._create_fhir_patient(patient)
        
        # Create Composition resource (clinical document structure)
        composition = self._create_composition(clinical_doc, patient.patient_id)
        
        # Create Condition resources (diagnoses)
        conditions = self._create_conditions(clinical_doc, patient.patient_id)
        
        # Create Observation resources (symptoms)
        observations = self._create_observations(clinical_doc, patient.patient_id)
        
        # Create CarePlan resource (treatment plan)
        care_plan = self._create_care_plan(clinical_doc, patient.patient_id)
        
        # Create MedicationRequest resources (medications)
        medication_requests = self._create_medication_requests(
            clinical_doc, patient.patient_id
        )
        
        # Build bundle entries
        entries = [
            BundleEntry(
                fullUrl=f"urn:uuid:{fhir_patient.id}",
                resource=fhir_patient
            ),
            BundleEntry(
                fullUrl=f"urn:uuid:{composition.id}",
                resource=composition
            )
        ]
        
        for condition in conditions:
            entries.append(
                BundleEntry(
                    fullUrl=f"urn:uuid:{condition.id}",
                    resource=condition
                )
            )
        
        for observation in observations:
            entries.append(
                BundleEntry(
                    fullUrl=f"urn:uuid:{observation.id}",
                    resource=observation
                )
            )
        
        if care_plan:
            entries.append(
                BundleEntry(
                    fullUrl=f"urn:uuid:{care_plan.id}",
                    resource=care_plan
                )
            )
        
        for med_request in medication_requests:
            entries.append(
                BundleEntry(
                    fullUrl=f"urn:uuid:{med_request.id}",
                    resource=med_request
                )
            )
        
        # Create bundle with timezone-aware timestamp
        bundle = Bundle(
            id=bundle_id,
            type="collection",
            timestamp=datetime.now(timezone.utc),
            entry=entries
        )
        
        return bundle
    
    def from_fhir_bundle(self, bundle: Bundle) -> ClinicalDocument:
        """
        Convert FHIR R4 bundle back to internal clinical document.
        
        Args:
            bundle: FHIR R4 Bundle
            
        Returns:
            Internal ClinicalDocument model
        """
        from datetime import timezone
        
        # Extract resources from bundle
        patient_resource = None
        composition_resource = None
        conditions = []
        observations = []
        care_plan = None
        medication_requests = []
        
        for entry in bundle.entry:
            resource = entry.resource
            # Use get_resource_type() method instead of resource_type attribute
            resource_type = resource.get_resource_type()
            
            if resource_type == "Patient":
                patient_resource = resource
            elif resource_type == "Composition":
                composition_resource = resource
            elif resource_type == "Condition":
                conditions.append(resource)
            elif resource_type == "Observation":
                observations.append(resource)
            elif resource_type == "CarePlan":
                care_plan = resource
            elif resource_type == "MedicationRequest":
                medication_requests.append(resource)
        
        # Extract patient_id from Patient resource
        patient_id = self._extract_patient_id(patient_resource)
        
        # Extract document metadata from Composition
        document_id = composition_resource.id if composition_resource else f"doc-{uuid4()}"
        session_id = f"sess-{uuid4()}"  # Session ID not stored in FHIR
        
        # Extract transcript from Composition text
        transcript = ""
        if composition_resource and composition_resource.text:
            transcript = composition_resource.text.div or ""
        
        # ClinicalDocument requires non-empty transcript, use placeholder if empty
        if not transcript:
            transcript = "[Transcript not preserved in FHIR]"
        
        # Extract clinical summary from Composition
        clinical_summary = ""
        if composition_resource and composition_resource.title:
            clinical_summary = composition_resource.title
        
        # Extract symptoms from Observations
        symptoms = []
        for obs in observations:
            if obs.code and obs.code.text:
                symptoms.append(obs.code.text)
        
        # Extract diagnoses from Conditions
        diagnosis = []
        icd10_codes = []
        for condition in conditions:
            if condition.code:
                if condition.code.text:
                    diagnosis.append(condition.code.text)
                # Extract ICD-10 codes
                if condition.code.coding:
                    for coding in condition.code.coding:
                        if coding.system == "http://hl7.org/fhir/sid/icd-10":
                            icd10_codes.append(coding.code)
        
        # Extract treatment plan from CarePlan
        treatment_plan = ""
        if care_plan and care_plan.description:
            treatment_plan = care_plan.description
        
        # Extract medications from MedicationRequests
        medications = []
        for med_req in medication_requests:
            med_dict = {}
            if med_req.medication and med_req.medication.concept:
                med_dict["name"] = med_req.medication.concept.text or "Unknown"
            if med_req.dosageInstruction:
                dosage_inst = med_req.dosageInstruction[0]
                if dosage_inst.text:
                    med_dict["dosage"] = dosage_inst.text
                if dosage_inst.timing and dosage_inst.timing.code:
                    med_dict["frequency"] = dosage_inst.timing.code.text or ""
            medications.append(med_dict)
        
        # Determine language from Composition
        language = "en-IN"  # Default
        if composition_resource and composition_resource.language:
            language = composition_resource.language
        
        # Create ClinicalDocument with timezone-aware datetime
        clinical_doc = ClinicalDocument(
            document_id=document_id,
            patient_id=patient_id,
            session_id=session_id,
            transcript=transcript,
            speaker_segments=[],  # Not preserved in FHIR
            clinical_summary=clinical_summary,
            symptoms=symptoms,
            diagnosis=diagnosis,
            treatment_plan=treatment_plan,
            medications=medications,
            icd10_codes=icd10_codes,
            language=language,
            created_at=datetime.now(timezone.utc),
            review_status="pending"
        )
        
        return clinical_doc
    
    def _create_fhir_patient(self, patient: Patient) -> FHIRPatient:
        """Create FHIR Patient resource from internal patient model."""
        # Handle empty or whitespace-only names
        name_parts = patient.name.split() if patient.name and patient.name.strip() else []
        
        fhir_patient = FHIRPatient(
            id=patient.patient_id,
            identifier=[
                Identifier(
                    system="https://healthid.ndhm.gov.in",
                    value=patient.abha_id
                )
            ],
            name=[
                HumanName(
                    text=patient.name if patient.name and patient.name.strip() else "Unknown",
                    family=name_parts[-1] if name_parts else "Unknown",
                    given=name_parts[:-1] if len(name_parts) > 1 else []
                )
            ],
            birthDate=patient.date_of_birth.date(),
            gender=self._map_gender(patient.gender)
        )
        
        return fhir_patient
    
    def _create_composition(
        self,
        clinical_doc: ClinicalDocument,
        patient_id: str
    ) -> Composition:
        """Create FHIR Composition resource for clinical document."""
        # Convert datetime to FHIR-compliant format
        date_str = self._format_fhir_datetime(clinical_doc.created_at)
        
        composition_dict = {
            "id": clinical_doc.document_id,
            "status": "final",
            "type": {
                "coding": [
                    {
                        "system": "http://loinc.org",
                        "code": "11488-4",
                        "display": "Consultation note"
                    }
                ]
            },
            "subject": [
                {
                    "reference": f"Patient/{patient_id}"
                }
            ],
            "date": date_str,
            "title": clinical_doc.clinical_summary,
            "author": [
                {
                    "display": "BharatHealth Agentic Orchestrator"
                }
            ],
            "section": [
                {
                    "title": "Clinical Summary",
                    "text": {
                        "status": "generated",
                        "div": clinical_doc.transcript
                    }
                }
            ],
            "language": clinical_doc.language
        }
        
        composition = Composition(**composition_dict)
        
        return composition
    
    def _create_conditions(
        self,
        clinical_doc: ClinicalDocument,
        patient_id: str
    ) -> List[Condition]:
        """Create FHIR Condition resources for diagnoses."""
        conditions = []
        
        for idx, diag in enumerate(clinical_doc.diagnosis):
            # Find matching ICD-10 code if available
            icd10_code = None
            if idx < len(clinical_doc.icd10_codes):
                icd10_code = clinical_doc.icd10_codes[idx]
            
            coding_list = [
                Coding(
                    system="http://snomed.info/sct",
                    display=diag
                )
            ]
            
            if icd10_code:
                coding_list.append(
                    Coding(
                        system="http://hl7.org/fhir/sid/icd-10",
                        code=icd10_code,
                        display=diag
                    )
                )
            
            # Convert datetime to FHIR-compliant format
            recorded_date = self._format_fhir_datetime(clinical_doc.created_at)
            
            condition = Condition(
                id=f"condition-{uuid4()}",
                clinicalStatus=CodeableConcept(
                    coding=[
                        Coding(
                            system="http://terminology.hl7.org/CodeSystem/condition-clinical",
                            code="active"
                        )
                    ]
                ),
                code=CodeableConcept(
                    coding=coding_list,
                    text=diag
                ),
                subject=Reference(reference=f"Patient/{patient_id}"),
                recordedDate=recorded_date
            )
            
            conditions.append(condition)
        
        return conditions
    
    def _create_observations(
        self,
        clinical_doc: ClinicalDocument,
        patient_id: str
    ) -> List[Observation]:
        """Create FHIR Observation resources for symptoms."""
        observations = []
        
        # Convert datetime to FHIR-compliant format
        effective_datetime = self._format_fhir_datetime(clinical_doc.created_at)
        
        for symptom in clinical_doc.symptoms:
            observation = Observation(
                id=f"obs-{uuid4()}",
                status="final",
                code=CodeableConcept(
                    coding=[
                        Coding(
                            system="http://snomed.info/sct",
                            display=symptom
                        )
                    ],
                    text=symptom
                ),
                subject=Reference(reference=f"Patient/{patient_id}"),
                effectiveDateTime=effective_datetime
            )
            
            observations.append(observation)
        
        return observations
    
    def _create_care_plan(
        self,
        clinical_doc: ClinicalDocument,
        patient_id: str
    ) -> Optional[CarePlan]:
        """Create FHIR CarePlan resource for treatment plan."""
        if not clinical_doc.treatment_plan:
            return None
        
        # Convert datetime to FHIR-compliant format
        created = self._format_fhir_datetime(clinical_doc.created_at)
        
        care_plan = CarePlan(
            id=f"careplan-{uuid4()}",
            status="active",
            intent="plan",
            subject=Reference(reference=f"Patient/{patient_id}"),
            description=clinical_doc.treatment_plan,
            created=created
        )
        
        return care_plan
    
    def _create_medication_requests(
        self,
        clinical_doc: ClinicalDocument,
        patient_id: str
    ) -> List[MedicationRequest]:
        """Create FHIR MedicationRequest resources for medications."""
        medication_requests = []
        
        # Convert datetime to FHIR-compliant format
        authored_on = self._format_fhir_datetime(clinical_doc.created_at)
        
        for med in clinical_doc.medications:
            med_name = med.get("name", "Unknown")
            dosage = med.get("dosage", "")
            frequency = med.get("frequency", "")
            
            med_request = MedicationRequest(
                id=f"medreq-{uuid4()}",
                status="active",
                intent="order",
                medication=CodeableReference(
                    concept=CodeableConcept(text=med_name)
                ),
                subject=Reference(reference=f"Patient/{patient_id}"),
                authoredOn=authored_on
            )
            
            # Add dosage instruction if available
            if dosage or frequency:
                from fhir.resources.dosage import Dosage
                dosage_text = f"{dosage} {frequency}".strip()
                med_request.dosageInstruction = [
                    Dosage(text=dosage_text)
                ]
            
            medication_requests.append(med_request)
        
        return medication_requests
    
    def _extract_patient_id(self, patient_resource: Optional[FHIRPatient]) -> str:
        """Extract patient ID from FHIR Patient resource."""
        if patient_resource and patient_resource.id:
            return patient_resource.id
        return f"pat-{uuid4()}"
    
    def _map_gender(self, gender: str) -> str:
        """Map internal gender code to FHIR gender."""
        gender_map = {
            "M": "male",
            "F": "female",
            "O": "other"
        }
        return gender_map.get(gender, "unknown")
    
    def validate_fhir(self, bundle: Bundle) -> Dict[str, Any]:
        """
        Validate FHIR bundle structure.
        
        Args:
            bundle: FHIR R4 Bundle to validate
            
        Returns:
            Validation result with status and any errors
        """
        errors = []
        
        # Check bundle type
        if bundle.type != "collection":
            errors.append(f"Invalid bundle type: {bundle.type}")
        
        # Check for required resources
        has_patient = False
        has_composition = False
        
        for entry in bundle.entry:
            resource = entry.resource
            # Use get_resource_type() method instead of resource_type attribute
            resource_type = resource.get_resource_type()
            if resource_type == "Patient":
                has_patient = True
            elif resource_type == "Composition":
                has_composition = True
        
        if not has_patient:
            errors.append("Bundle missing Patient resource")
        if not has_composition:
            errors.append("Bundle missing Composition resource")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
