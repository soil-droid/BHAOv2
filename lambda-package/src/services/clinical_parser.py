"""
Clinical document parser for extracting structured data from unstructured clinical text.

Uses Amazon Bedrock for AI-powered extraction of symptoms, diagnosis, and treatment plans.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

from src.services.bedrock_client import BedrockClient, BedrockClientError
from src.models.clinical_document import ClinicalDocument
from src.models.enums import LanguageCode

logger = logging.getLogger(__name__)


class ClinicalParserError(Exception):
    """Base exception for clinical parser errors."""
    pass


class ClinicalDocumentParser:
    """
    Parser for unstructured clinical text using Amazon Bedrock.
    
    Extracts structured clinical information including:
    - Symptoms
    - Diagnosis
    - Treatment plan
    - Medications
    - ICD-10 codes (preliminary suggestions)
    """
    
    def __init__(self, bedrock_client: Optional[BedrockClient] = None):
        """
        Initialize clinical document parser.
        
        Args:
            bedrock_client: Optional BedrockClient instance (creates new if not provided)
        """
        self.bedrock_client = bedrock_client or BedrockClient()
        logger.info("Initialized ClinicalDocumentParser")
    
    async def parse_clinical_text(
        self,
        transcript: str,
        language: LanguageCode,
        patient_id: str,
        session_id: str,
        document_id: Optional[str] = None
    ) -> ClinicalDocument:
        """
        Parse unstructured clinical text into structured document.
        
        Args:
            transcript: Raw clinical conversation transcript
            language: Language of the transcript
            patient_id: Patient identifier
            session_id: Session identifier
            document_id: Optional document ID (generated if not provided)
        
        Returns:
            ClinicalDocument with extracted structured data
        
        Raises:
            ClinicalParserError: If parsing fails
        """
        if not transcript or not transcript.strip():
            raise ClinicalParserError("Transcript cannot be empty")
        
        try:
            logger.info(f"Parsing clinical text for session {session_id}")
            
            # Extract structured data using Bedrock
            extracted_data = await self._extract_clinical_data(transcript, language)
            
            # Generate document ID if not provided
            if not document_id:
                document_id = f"doc_{session_id}_{int(datetime.utcnow().timestamp())}"
            
            # Create clinical document
            clinical_doc = ClinicalDocument(
                document_id=document_id,
                patient_id=patient_id,
                session_id=session_id,
                transcript=transcript,
                speaker_segments=extracted_data.get("speaker_segments", []),
                clinical_summary=extracted_data.get("clinical_summary", ""),
                symptoms=extracted_data.get("symptoms", []),
                diagnosis=extracted_data.get("diagnosis", []),
                treatment_plan=extracted_data.get("treatment_plan", ""),
                medications=extracted_data.get("medications", []),
                icd10_codes=extracted_data.get("icd10_codes", []),
                language=language,
                created_at=datetime.utcnow(),
                review_status="pending"
            )
            
            logger.info(f"Successfully parsed clinical document {document_id}")
            return clinical_doc
            
        except BedrockClientError as e:
            logger.error(f"Bedrock error during parsing: {str(e)}")
            raise ClinicalParserError(f"AI extraction failed: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error during parsing: {str(e)}")
            raise ClinicalParserError(f"Parsing failed: {str(e)}")
    
    async def _extract_clinical_data(
        self,
        transcript: str,
        language: LanguageCode
    ) -> Dict[str, Any]:
        """
        Extract structured clinical data from transcript using Bedrock.
        
        Args:
            transcript: Clinical conversation transcript
            language: Language of the transcript
        
        Returns:
            Dictionary with extracted clinical data
        """
        # Build extraction prompt
        system_prompt = self._build_extraction_system_prompt(language)
        user_prompt = self._build_extraction_user_prompt(transcript)
        
        # Invoke Bedrock for extraction
        response = await self.bedrock_client.invoke_model(
            prompt=user_prompt,
            system_prompt=system_prompt,
            max_tokens=4096,
            temperature=0.3  # Lower temperature for more consistent extraction
        )
        
        # Parse the response
        extracted_data = self._parse_extraction_response(response["content"])
        
        return extracted_data
    
    def _build_extraction_system_prompt(self, language: LanguageCode) -> str:
        """Build system prompt for clinical data extraction."""
        return f"""You are a medical AI assistant specialized in extracting structured clinical information from medical transcripts.

Your task is to analyze clinical conversations and extract:
1. Clinical Summary: A concise summary of the consultation
2. Symptoms: List of symptoms mentioned by the patient
3. Diagnosis: List of diagnoses made by the doctor
4. Treatment Plan: The recommended treatment approach
5. Medications: List of prescribed medications with dosage and frequency
6. ICD-10 Codes: Preliminary ICD-10 codes for the diagnoses (these will be validated separately)

The transcript is in language code: {language.value}

Output your response in the following JSON format:
{{
  "clinical_summary": "Brief summary of the consultation",
  "symptoms": ["symptom1", "symptom2"],
  "diagnosis": ["diagnosis1", "diagnosis2"],
  "treatment_plan": "Detailed treatment plan",
  "medications": [
    {{
      "name": "medication name",
      "dosage": "dosage amount",
      "frequency": "frequency of administration",
      "duration": "duration of treatment"
    }}
  ],
  "icd10_codes": ["code1", "code2"]
}}

Be accurate and extract only information explicitly mentioned in the transcript. If information is not available, use empty arrays or empty strings."""
    
    def _build_extraction_user_prompt(self, transcript: str) -> str:
        """Build user prompt with transcript."""
        return f"""Please extract structured clinical information from the following medical transcript:

<transcript>
{transcript}
</transcript>

Provide the extracted information in the specified JSON format."""
    
    def _parse_extraction_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse Bedrock response into structured data.
        
        Args:
            response_text: Raw response from Bedrock
        
        Returns:
            Dictionary with extracted clinical data
        """
        import json
        import re
        
        try:
            # Try to extract JSON from response
            # Look for JSON block in markdown code fence or plain JSON
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                # Try to find JSON object directly
                json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                else:
                    raise ValueError("No JSON found in response")
            
            # Parse JSON
            data = json.loads(json_str)
            
            # Validate and normalize structure
            return {
                "clinical_summary": data.get("clinical_summary", ""),
                "symptoms": data.get("symptoms", []),
                "diagnosis": data.get("diagnosis", []),
                "treatment_plan": data.get("treatment_plan", ""),
                "medications": data.get("medications", []),
                "icd10_codes": data.get("icd10_codes", []),
                "speaker_segments": []  # Not extracted in this version
            }
            
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"Failed to parse JSON from response: {str(e)}")
            # Return minimal structure if parsing fails
            return {
                "clinical_summary": response_text[:500] if response_text else "",
                "symptoms": [],
                "diagnosis": [],
                "treatment_plan": "",
                "medications": [],
                "icd10_codes": [],
                "speaker_segments": []
            }
    
    async def extract_symptoms(self, transcript: str) -> List[str]:
        """
        Extract only symptoms from clinical text.
        
        Args:
            transcript: Clinical conversation transcript
        
        Returns:
            List of identified symptoms
        """
        prompt = f"""Extract all symptoms mentioned in this clinical transcript:

{transcript}

List only the symptoms, one per line."""
        
        response = await self.bedrock_client.invoke_model(
            prompt=prompt,
            max_tokens=1024,
            temperature=0.3
        )
        
        # Parse symptoms from response
        symptoms = [
            line.strip().lstrip('-•*').strip()
            for line in response["content"].split('\n')
            if line.strip() and not line.strip().startswith('#')
        ]
        
        return symptoms[:20]  # Limit to 20 symptoms
    
    async def extract_diagnosis(self, transcript: str) -> List[str]:
        """
        Extract only diagnoses from clinical text.
        
        Args:
            transcript: Clinical conversation transcript
        
        Returns:
            List of identified diagnoses
        """
        prompt = f"""Extract all diagnoses mentioned by the doctor in this clinical transcript:

{transcript}

List only the diagnoses, one per line."""
        
        response = await self.bedrock_client.invoke_model(
            prompt=prompt,
            max_tokens=1024,
            temperature=0.3
        )
        
        # Parse diagnoses from response
        diagnoses = [
            line.strip().lstrip('-•*').strip()
            for line in response["content"].split('\n')
            if line.strip() and not line.strip().startswith('#')
        ]
        
        return diagnoses[:10]  # Limit to 10 diagnoses
    
    async def extract_treatment_plan(self, transcript: str) -> str:
        """
        Extract treatment plan from clinical text.
        
        Args:
            transcript: Clinical conversation transcript
        
        Returns:
            Treatment plan text
        """
        prompt = f"""Extract the treatment plan recommended by the doctor in this clinical transcript:

{transcript}

Provide a clear, structured treatment plan."""
        
        response = await self.bedrock_client.invoke_model(
            prompt=prompt,
            max_tokens=2048,
            temperature=0.3
        )
        
        return response["content"].strip()
