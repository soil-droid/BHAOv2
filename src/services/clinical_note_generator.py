"""
Clinical note generator for creating structured medical documentation.

Generates formatted clinical notes from parsed clinical data with multi-language support.
"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime

from src.models.clinical_document import ClinicalDocument
from src.models.patient import Patient
from src.models.enums import LanguageCode
from src.services.bedrock_client import BedrockClient, BedrockClientError

logger = logging.getLogger(__name__)


class ClinicalNoteGeneratorError(Exception):
    """Base exception for clinical note generator errors."""
    pass


class ClinicalNoteGenerator:
    """
    Generator for structured clinical notes from parsed clinical data.
    
    Features:
    - Standard medical documentation format (SOAP notes)
    - Multi-language output support (22 Indian languages)
    - Professional medical terminology
    - Structured sections: Chief Complaint, History, Examination, Assessment, Plan
    """
    
    def __init__(self, bedrock_client: Optional[BedrockClient] = None):
        """
        Initialize clinical note generator.
        
        Args:
            bedrock_client: Optional BedrockClient instance (creates new if not provided)
        """
        self.bedrock_client = bedrock_client or BedrockClient()
        logger.info("Initialized ClinicalNoteGenerator")
    
    async def generate_clinical_note(
        self,
        clinical_doc: ClinicalDocument,
        patient: Patient,
        output_language: Optional[LanguageCode] = None,
        format_type: str = "soap"
    ) -> str:
        """
        Generate structured clinical note from clinical document.
        
        Args:
            clinical_doc: Parsed clinical document
            patient: Patient information
            output_language: Target language for note (defaults to patient's preferred language)
            format_type: Note format type ("soap", "narrative", "structured")
        
        Returns:
            Formatted clinical note as string
        
        Raises:
            ClinicalNoteGeneratorError: If generation fails
        """
        if not output_language:
            output_language = patient.preferred_language
        
        try:
            logger.info(f"Generating {format_type} clinical note for document {clinical_doc.document_id}")
            
            if format_type == "soap":
                note = await self._generate_soap_note(clinical_doc, patient, output_language)
            elif format_type == "narrative":
                note = await self._generate_narrative_note(clinical_doc, patient, output_language)
            elif format_type == "structured":
                note = self._generate_structured_note(clinical_doc, patient, output_language)
            else:
                raise ClinicalNoteGeneratorError(f"Unsupported format type: {format_type}")
            
            logger.info(f"Successfully generated clinical note in {output_language.value}")
            return note
            
        except BedrockClientError as e:
            logger.error(f"Bedrock error during note generation: {str(e)}")
            raise ClinicalNoteGeneratorError(f"AI generation failed: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error during note generation: {str(e)}")
            raise ClinicalNoteGeneratorError(f"Note generation failed: {str(e)}")
    
    async def _generate_soap_note(
        self,
        clinical_doc: ClinicalDocument,
        patient: Patient,
        language: LanguageCode
    ) -> str:
        """
        Generate SOAP (Subjective, Objective, Assessment, Plan) format note.
        
        Args:
            clinical_doc: Clinical document
            patient: Patient information
            language: Target language
        
        Returns:
            SOAP formatted clinical note
        """
        # Build context for AI generation
        system_prompt = self._build_soap_system_prompt(language)
        user_prompt = self._build_soap_user_prompt(clinical_doc, patient)
        
        # Generate note using Bedrock
        response = await self.bedrock_client.invoke_model(
            prompt=user_prompt,
            system_prompt=system_prompt,
            max_tokens=3072,
            temperature=0.5
        )
        
        return response["content"].strip()
    
    async def _generate_narrative_note(
        self,
        clinical_doc: ClinicalDocument,
        patient: Patient,
        language: LanguageCode
    ) -> str:
        """
        Generate narrative format clinical note.
        
        Args:
            clinical_doc: Clinical document
            patient: Patient information
            language: Target language
        
        Returns:
            Narrative formatted clinical note
        """
        system_prompt = f"""You are a medical documentation specialist. Generate a narrative clinical note in {language.value} language.

The note should be a flowing narrative that tells the story of the patient encounter, including:
- Patient presentation and chief complaint
- History of present illness
- Clinical findings
- Assessment and diagnosis
- Treatment plan and recommendations

Use professional medical language appropriate for {language.value}."""
        
        user_prompt = f"""Generate a narrative clinical note for this patient encounter:

Patient: {patient.name} (ABHA ID: {patient.abha_id})
Date: {clinical_doc.created_at.strftime('%Y-%m-%d')}

Clinical Summary: {clinical_doc.clinical_summary}

Symptoms: {', '.join(clinical_doc.symptoms)}

Diagnosis: {', '.join(clinical_doc.diagnosis)}

Treatment Plan: {clinical_doc.treatment_plan}

Medications: {self._format_medications(clinical_doc.medications)}

Generate a professional narrative clinical note."""
        
        response = await self.bedrock_client.invoke_model(
            prompt=user_prompt,
            system_prompt=system_prompt,
            max_tokens=3072,
            temperature=0.5
        )
        
        return response["content"].strip()
    
    def _generate_structured_note(
        self,
        clinical_doc: ClinicalDocument,
        patient: Patient,
        language: LanguageCode
    ) -> str:
        """
        Generate structured format clinical note (template-based, no AI).
        
        Args:
            clinical_doc: Clinical document
            patient: Patient information
            language: Target language
        
        Returns:
            Structured formatted clinical note
        """
        # Get language-specific section headers
        headers = self._get_section_headers(language)
        
        # Build structured note
        note_parts = [
            f"{'='*60}",
            f"{headers['title']}",
            f"{'='*60}",
            "",
            f"{headers['patient_info']}:",
            f"  {headers['name']}: {patient.name}",
            f"  {headers['abha_id']}: {patient.abha_id}",
            f"  {headers['date']}: {clinical_doc.created_at.strftime('%Y-%m-%d %H:%M')}",
            f"  {headers['document_id']}: {clinical_doc.document_id}",
            "",
            f"{headers['clinical_summary']}:",
            f"  {clinical_doc.clinical_summary}",
            "",
            f"{headers['symptoms']}:",
        ]
        
        for symptom in clinical_doc.symptoms:
            note_parts.append(f"  - {symptom}")
        
        note_parts.extend([
            "",
            f"{headers['diagnosis']}:",
        ])
        
        for dx in clinical_doc.diagnosis:
            note_parts.append(f"  - {dx}")
        
        if clinical_doc.icd10_codes:
            note_parts.extend([
                "",
                f"{headers['icd10_codes']}:",
            ])
            for code in clinical_doc.icd10_codes:
                note_parts.append(f"  - {code}")
        
        note_parts.extend([
            "",
            f"{headers['treatment_plan']}:",
            f"  {clinical_doc.treatment_plan}",
            "",
            f"{headers['medications']}:",
        ])
        
        if clinical_doc.medications:
            for med in clinical_doc.medications:
                med_str = f"  - {med.get('name', 'Unknown')}"
                if med.get('dosage'):
                    med_str += f" {med['dosage']}"
                if med.get('frequency'):
                    med_str += f", {med['frequency']}"
                if med.get('duration'):
                    med_str += f", {headers['duration']}: {med['duration']}"
                note_parts.append(med_str)
        else:
            note_parts.append(f"  {headers['none']}")
        
        note_parts.extend([
            "",
            f"{headers['review_status']}: {clinical_doc.review_status}",
            "",
            f"{'='*60}",
        ])
        
        return '\n'.join(note_parts)
    
    def _build_soap_system_prompt(self, language: LanguageCode) -> str:
        """Build system prompt for SOAP note generation."""
        return f"""You are a medical documentation specialist. Generate a SOAP (Subjective, Objective, Assessment, Plan) format clinical note in {language.value} language.

SOAP Format Structure:
- S (Subjective): Patient's complaints, symptoms, and history in their own words
- O (Objective): Clinical findings, vital signs, examination results
- A (Assessment): Diagnosis and clinical impression
- P (Plan): Treatment plan, medications, follow-up instructions

Use professional medical terminology appropriate for {language.value}. Be concise but comprehensive."""
    
    def _build_soap_user_prompt(
        self,
        clinical_doc: ClinicalDocument,
        patient: Patient
    ) -> str:
        """Build user prompt for SOAP note generation."""
        return f"""Generate a SOAP format clinical note for this patient encounter:

Patient Information:
- Name: {patient.name}
- ABHA ID: {patient.abha_id}
- Date of Birth: {patient.date_of_birth.strftime('%Y-%m-%d')}
- Gender: {patient.gender}
- Date of Visit: {clinical_doc.created_at.strftime('%Y-%m-%d')}

Clinical Data:
- Clinical Summary: {clinical_doc.clinical_summary}
- Symptoms: {', '.join(clinical_doc.symptoms) if clinical_doc.symptoms else 'None documented'}
- Diagnosis: {', '.join(clinical_doc.diagnosis) if clinical_doc.diagnosis else 'Pending'}
- Treatment Plan: {clinical_doc.treatment_plan}
- Medications: {self._format_medications(clinical_doc.medications)}
- ICD-10 Codes: {', '.join(clinical_doc.icd10_codes) if clinical_doc.icd10_codes else 'None assigned'}

Generate a professional SOAP note based on this information."""
    
    def _format_medications(self, medications: list) -> str:
        """Format medications list for display."""
        if not medications:
            return "None prescribed"
        
        med_strings = []
        for med in medications:
            med_str = med.get('name', 'Unknown')
            if med.get('dosage'):
                med_str += f" {med['dosage']}"
            if med.get('frequency'):
                med_str += f" {med['frequency']}"
            med_strings.append(med_str)
        
        return '; '.join(med_strings)
    
    def _get_section_headers(self, language: LanguageCode) -> Dict[str, str]:
        """
        Get section headers in the specified language.
        
        Args:
            language: Target language
        
        Returns:
            Dictionary of section headers
        """
        # Language-specific headers
        headers_map = {
            LanguageCode.ENGLISH: {
                'title': 'CLINICAL NOTE',
                'patient_info': 'Patient Information',
                'name': 'Name',
                'abha_id': 'ABHA ID',
                'date': 'Date',
                'document_id': 'Document ID',
                'clinical_summary': 'Clinical Summary',
                'symptoms': 'Symptoms',
                'diagnosis': 'Diagnosis',
                'icd10_codes': 'ICD-10 Codes',
                'treatment_plan': 'Treatment Plan',
                'medications': 'Medications',
                'duration': 'Duration',
                'none': 'None',
                'review_status': 'Review Status'
            },
            LanguageCode.HINDI: {
                'title': 'चिकित्सा नोट',
                'patient_info': 'रोगी की जानकारी',
                'name': 'नाम',
                'abha_id': 'आभा आईडी',
                'date': 'तारीख',
                'document_id': 'दस्तावेज़ आईडी',
                'clinical_summary': 'चिकित्सा सारांश',
                'symptoms': 'लक्षण',
                'diagnosis': 'निदान',
                'icd10_codes': 'आईसीडी-10 कोड',
                'treatment_plan': 'उपचार योजना',
                'medications': 'दवाएं',
                'duration': 'अवधि',
                'none': 'कोई नहीं',
                'review_status': 'समीक्षा स्थिति'
            },
            LanguageCode.MARATHI: {
                'title': 'वैद्यकीय नोंद',
                'patient_info': 'रुग्णाची माहिती',
                'name': 'नाव',
                'abha_id': 'आभा आयडी',
                'date': 'तारीख',
                'document_id': 'दस्तऐवज आयडी',
                'clinical_summary': 'वैद्यकीय सारांश',
                'symptoms': 'लक्षणे',
                'diagnosis': 'निदान',
                'icd10_codes': 'आयसीडी-10 कोड',
                'treatment_plan': 'उपचार योजना',
                'medications': 'औषधे',
                'duration': 'कालावधी',
                'none': 'काहीही नाही',
                'review_status': 'पुनरावलोकन स्थिती'
            }
        }
        
        # Return headers for specified language, default to English
        return headers_map.get(language, headers_map[LanguageCode.ENGLISH])
    
    async def translate_note(
        self,
        note: str,
        source_language: LanguageCode,
        target_language: LanguageCode
    ) -> str:
        """
        Translate clinical note from one language to another.
        
        Args:
            note: Clinical note text
            source_language: Source language
            target_language: Target language
        
        Returns:
            Translated clinical note
        
        Raises:
            ClinicalNoteGeneratorError: If translation fails
        """
        if source_language == target_language:
            return note
        
        try:
            logger.info(f"Translating note from {source_language.value} to {target_language.value}")
            
            system_prompt = f"""You are a medical translator. Translate the clinical note from {source_language.value} to {target_language.value}.

Preserve:
- Medical terminology accuracy
- Professional tone
- Document structure and formatting
- All clinical information

Ensure the translation is culturally appropriate and uses standard medical terminology in {target_language.value}."""
            
            user_prompt = f"""Translate this clinical note to {target_language.value}:

{note}"""
            
            response = await self.bedrock_client.invoke_model(
                prompt=user_prompt,
                system_prompt=system_prompt,
                max_tokens=4096,
                temperature=0.3
            )
            
            return response["content"].strip()
            
        except BedrockClientError as e:
            logger.error(f"Translation failed: {str(e)}")
            raise ClinicalNoteGeneratorError(f"Translation failed: {str(e)}")
    
    def format_for_export(
        self,
        note: str,
        format: str = "text"
    ) -> str:
        """
        Format clinical note for export.
        
        Args:
            note: Clinical note text
            format: Export format ("text", "html", "markdown")
        
        Returns:
            Formatted note
        """
        if format == "text":
            return note
        elif format == "html":
            return self._format_as_html(note)
        elif format == "markdown":
            return self._format_as_markdown(note)
        else:
            return note
    
    def _format_as_html(self, note: str) -> str:
        """Format note as HTML."""
        lines = note.split('\n')
        html_lines = ['<div class="clinical-note">']
        
        for line in lines:
            if line.startswith('='):
                continue
            elif line.strip().endswith(':') and not line.startswith(' '):
                html_lines.append(f'<h3>{line.strip()}</h3>')
            elif line.startswith('  - '):
                html_lines.append(f'<li>{line.strip()[2:]}</li>')
            elif line.strip():
                html_lines.append(f'<p>{line.strip()}</p>')
        
        html_lines.append('</div>')
        return '\n'.join(html_lines)
    
    def _format_as_markdown(self, note: str) -> str:
        """Format note as Markdown."""
        lines = note.split('\n')
        md_lines = []
        
        for line in lines:
            if line.startswith('='):
                continue
            elif line.strip().endswith(':') and not line.startswith(' '):
                md_lines.append(f'## {line.strip()}')
            elif line.startswith('  - '):
                md_lines.append(f'- {line.strip()[2:]}')
            else:
                md_lines.append(line)
        
        return '\n'.join(md_lines)
