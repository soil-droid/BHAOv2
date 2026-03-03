"""
ICD-10 code validation and lookup service.

Provides mock ICD-10 code database with 100+ common codes for validation and search.
"""

import logging
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ICD10Code:
    """
    ICD-10 code data structure.
    
    Attributes:
        code: ICD-10 code (e.g., "J06.9")
        description: Full description of the code
        category: High-level category
        subcategory: Subcategory for organization
    """
    code: str
    description: str
    category: str
    subcategory: str


class ICD10Service:
    """
    ICD-10 code validation and lookup service.
    
    Provides mock database of 100+ common ICD-10 codes for:
    - Code validation
    - Code search by diagnosis/procedure
    - Code description lookup
    """
    
    def __init__(self):
        """Initialize ICD-10 service with mock code database."""
        self.codes = self._initialize_code_database()
        self.code_index = {code.code: code for code in self.codes}
        logger.info(f"Initialized ICD10Service with {len(self.codes)} codes")
    
    def _initialize_code_database(self) -> List[ICD10Code]:
        """
        Initialize mock ICD-10 code database with 100+ common codes.
        
        Returns:
            List of ICD10Code objects
        """
        codes = [
            # Infectious and parasitic diseases (A00-B99)
            ICD10Code("A09", "Infectious gastroenteritis and colitis, unspecified", "Infectious diseases", "Intestinal infections"),
            ICD10Code("A41.9", "Sepsis, unspecified organism", "Infectious diseases", "Bacterial infections"),
            ICD10Code("B34.9", "Viral infection, unspecified", "Infectious diseases", "Viral infections"),
            
            # Neoplasms (C00-D49)
            ICD10Code("C50.9", "Malignant neoplasm of breast, unspecified", "Neoplasms", "Malignant neoplasms"),
            ICD10Code("D12.6", "Benign neoplasm of colon, unspecified", "Neoplasms", "Benign neoplasms"),
            
            # Diseases of the blood (D50-D89)
            ICD10Code("D50.9", "Iron deficiency anemia, unspecified", "Blood diseases", "Anemias"),
            ICD10Code("D64.9", "Anemia, unspecified", "Blood diseases", "Anemias"),
            
            # Endocrine, nutritional and metabolic diseases (E00-E89)
            ICD10Code("E11.9", "Type 2 diabetes mellitus without complications", "Endocrine diseases", "Diabetes"),
            ICD10Code("E11.65", "Type 2 diabetes mellitus with hyperglycemia", "Endocrine diseases", "Diabetes"),
            ICD10Code("E10.9", "Type 1 diabetes mellitus without complications", "Endocrine diseases", "Diabetes"),
            ICD10Code("E66.9", "Obesity, unspecified", "Endocrine diseases", "Obesity"),
            ICD10Code("E78.5", "Hyperlipidemia, unspecified", "Endocrine diseases", "Lipid disorders"),
            ICD10Code("E03.9", "Hypothyroidism, unspecified", "Endocrine diseases", "Thyroid disorders"),
            ICD10Code("E05.90", "Thyrotoxicosis, unspecified", "Endocrine diseases", "Thyroid disorders"),
            
            # Mental and behavioral disorders (F00-F99)
            ICD10Code("F32.9", "Major depressive disorder, single episode, unspecified", "Mental disorders", "Mood disorders"),
            ICD10Code("F41.9", "Anxiety disorder, unspecified", "Mental disorders", "Anxiety disorders"),
            ICD10Code("F10.20", "Alcohol dependence, uncomplicated", "Mental disorders", "Substance use"),
            
            # Diseases of the nervous system (G00-G99)
            ICD10Code("G43.909", "Migraine, unspecified, not intractable, without status migrainosus", "Nervous system", "Headaches"),
            ICD10Code("G44.1", "Vascular headache, not elsewhere classified", "Nervous system", "Headaches"),
            ICD10Code("G47.00", "Insomnia, unspecified", "Nervous system", "Sleep disorders"),
            
            # Diseases of the eye (H00-H59)
            ICD10Code("H52.4", "Presbyopia", "Eye diseases", "Refractive errors"),
            ICD10Code("H10.9", "Conjunctivitis, unspecified", "Eye diseases", "Conjunctival disorders"),
            
            # Diseases of the ear (H60-H95)
            ICD10Code("H66.90", "Otitis media, unspecified, unspecified ear", "Ear diseases", "Middle ear disorders"),
            ICD10Code("H91.90", "Unspecified hearing loss, unspecified ear", "Ear diseases", "Hearing loss"),
            
            # Diseases of the circulatory system (I00-I99)
            ICD10Code("I10", "Essential (primary) hypertension", "Circulatory diseases", "Hypertension"),
            ICD10Code("I25.10", "Atherosclerotic heart disease of native coronary artery without angina pectoris", "Circulatory diseases", "Ischemic heart disease"),
            ICD10Code("I48.91", "Unspecified atrial fibrillation", "Circulatory diseases", "Cardiac arrhythmias"),
            ICD10Code("I50.9", "Heart failure, unspecified", "Circulatory diseases", "Heart failure"),
            ICD10Code("I63.9", "Cerebral infarction, unspecified", "Circulatory diseases", "Cerebrovascular disease"),
            
            # Diseases of the respiratory system (J00-J99)
            ICD10Code("J00", "Acute nasopharyngitis (common cold)", "Respiratory diseases", "Upper respiratory"),
            ICD10Code("J02.9", "Acute pharyngitis, unspecified", "Respiratory diseases", "Upper respiratory"),
            ICD10Code("J06.9", "Acute upper respiratory infection, unspecified", "Respiratory diseases", "Upper respiratory"),
            ICD10Code("J18.9", "Pneumonia, unspecified organism", "Respiratory diseases", "Lower respiratory"),
            ICD10Code("J20.9", "Acute bronchitis, unspecified", "Respiratory diseases", "Lower respiratory"),
            ICD10Code("J44.0", "Chronic obstructive pulmonary disease with acute lower respiratory infection", "Respiratory diseases", "COPD"),
            ICD10Code("J44.9", "Chronic obstructive pulmonary disease, unspecified", "Respiratory diseases", "COPD"),
            ICD10Code("J45.909", "Unspecified asthma, uncomplicated", "Respiratory diseases", "Asthma"),
            
            # Diseases of the digestive system (K00-K95)
            ICD10Code("K21.9", "Gastro-esophageal reflux disease without esophagitis", "Digestive diseases", "Esophageal disorders"),
            ICD10Code("K29.70", "Gastritis, unspecified, without bleeding", "Digestive diseases", "Gastric disorders"),
            ICD10Code("K30", "Functional dyspepsia", "Digestive diseases", "Gastric disorders"),
            ICD10Code("K58.9", "Irritable bowel syndrome without diarrhea", "Digestive diseases", "Intestinal disorders"),
            ICD10Code("K59.00", "Constipation, unspecified", "Digestive diseases", "Intestinal disorders"),
            ICD10Code("K80.20", "Calculus of gallbladder without cholecystitis without obstruction", "Digestive diseases", "Gallbladder disorders"),
            
            # Diseases of the skin (L00-L99)
            ICD10Code("L20.9", "Atopic dermatitis, unspecified", "Skin diseases", "Dermatitis"),
            ICD10Code("L30.9", "Dermatitis, unspecified", "Skin diseases", "Dermatitis"),
            ICD10Code("L50.9", "Urticaria, unspecified", "Skin diseases", "Urticaria"),
            ICD10Code("L70.0", "Acne vulgaris", "Skin diseases", "Acne"),
            
            # Diseases of the musculoskeletal system (M00-M99)
            ICD10Code("M25.50", "Pain in unspecified joint", "Musculoskeletal diseases", "Joint disorders"),
            ICD10Code("M54.5", "Low back pain", "Musculoskeletal diseases", "Dorsopathies"),
            ICD10Code("M79.3", "Panniculitis, unspecified", "Musculoskeletal diseases", "Soft tissue disorders"),
            ICD10Code("M19.90", "Unspecified osteoarthritis, unspecified site", "Musculoskeletal diseases", "Arthropathies"),
            ICD10Code("M81.0", "Age-related osteoporosis without current pathological fracture", "Musculoskeletal diseases", "Osteopathies"),
            
            # Diseases of the genitourinary system (N00-N99)
            ICD10Code("N39.0", "Urinary tract infection, site not specified", "Genitourinary diseases", "Urinary disorders"),
            ICD10Code("N18.9", "Chronic kidney disease, unspecified", "Genitourinary diseases", "Renal disorders"),
            ICD10Code("N40.0", "Benign prostatic hyperplasia without lower urinary tract symptoms", "Genitourinary diseases", "Male genital disorders"),
            ICD10Code("N92.0", "Excessive and frequent menstruation with regular cycle", "Genitourinary diseases", "Female genital disorders"),
            
            # Pregnancy, childbirth (O00-O9A)
            ICD10Code("O80", "Encounter for full-term uncomplicated delivery", "Pregnancy", "Delivery"),
            ICD10Code("O21.9", "Vomiting of pregnancy, unspecified", "Pregnancy", "Complications"),
            
            # Symptoms, signs and abnormal findings (R00-R99)
            ICD10Code("R05", "Cough", "Symptoms and signs", "Respiratory symptoms"),
            ICD10Code("R06.02", "Shortness of breath", "Symptoms and signs", "Respiratory symptoms"),
            ICD10Code("R10.9", "Unspecified abdominal pain", "Symptoms and signs", "Digestive symptoms"),
            ICD10Code("R50.9", "Fever, unspecified", "Symptoms and signs", "General symptoms"),
            ICD10Code("R51", "Headache", "Symptoms and signs", "Nervous system symptoms"),
            ICD10Code("R53.83", "Other fatigue", "Symptoms and signs", "General symptoms"),
            ICD10Code("R11.0", "Nausea", "Symptoms and signs", "Digestive symptoms"),
            ICD10Code("R11.10", "Vomiting, unspecified", "Symptoms and signs", "Digestive symptoms"),
            ICD10Code("R42", "Dizziness and giddiness", "Symptoms and signs", "Nervous system symptoms"),
            ICD10Code("R07.9", "Chest pain, unspecified", "Symptoms and signs", "Circulatory symptoms"),
            
            # Injury, poisoning (S00-T88)
            ICD10Code("S06.0X0A", "Concussion without loss of consciousness, initial encounter", "Injuries", "Head injuries"),
            ICD10Code("S82.90XA", "Unspecified fracture of unspecified lower leg, initial encounter", "Injuries", "Fractures"),
            ICD10Code("T14.90", "Injury, unspecified", "Injuries", "Unspecified injuries"),
            
            # External causes (V00-Y99)
            ICD10Code("W19.XXXA", "Unspecified fall, initial encounter", "External causes", "Falls"),
            
            # Factors influencing health status (Z00-Z99)
            ICD10Code("Z00.00", "Encounter for general adult medical examination without abnormal findings", "Health status", "Health examinations"),
            ICD10Code("Z23", "Encounter for immunization", "Health status", "Immunization"),
            ICD10Code("Z79.4", "Long term (current) use of insulin", "Health status", "Drug therapy"),
            ICD10Code("Z79.899", "Other long term (current) drug therapy", "Health status", "Drug therapy"),
            ICD10Code("Z87.891", "Personal history of nicotine dependence", "Health status", "Personal history"),
            
            # Additional common codes
            ICD10Code("E87.6", "Hypokalemia", "Endocrine diseases", "Electrolyte disorders"),
            ICD10Code("N17.9", "Acute kidney failure, unspecified", "Genitourinary diseases", "Renal disorders"),
            ICD10Code("J96.00", "Acute respiratory failure, unspecified whether with hypoxia or hypercapnia", "Respiratory diseases", "Respiratory failure"),
            ICD10Code("I21.9", "Acute myocardial infarction, unspecified", "Circulatory diseases", "Ischemic heart disease"),
            ICD10Code("G40.909", "Epilepsy, unspecified, not intractable, without status epilepticus", "Nervous system", "Epilepsy"),
            ICD10Code("F17.200", "Nicotine dependence, unspecified, uncomplicated", "Mental disorders", "Substance use"),
            ICD10Code("Z68.41", "Body mass index (BMI) 40.0-44.9, adult", "Health status", "BMI"),
            ICD10Code("E86.0", "Dehydration", "Endocrine diseases", "Fluid disorders"),
            ICD10Code("R63.4", "Abnormal weight loss", "Symptoms and signs", "General symptoms"),
            ICD10Code("R63.5", "Abnormal weight gain", "Symptoms and signs", "General symptoms"),
            ICD10Code("M62.81", "Muscle weakness (generalized)", "Musculoskeletal diseases", "Muscle disorders"),
            ICD10Code("G89.29", "Other chronic pain", "Nervous system", "Pain"),
            ICD10Code("F43.10", "Post-traumatic stress disorder, unspecified", "Mental disorders", "Stress disorders"),
            ICD10Code("Z51.11", "Encounter for antineoplastic chemotherapy", "Health status", "Aftercare"),
            ICD10Code("C34.90", "Malignant neoplasm of unspecified part of unspecified bronchus or lung", "Neoplasms", "Malignant neoplasms"),
            ICD10Code("I11.0", "Hypertensive heart disease with heart failure", "Circulatory diseases", "Hypertension"),
            ICD10Code("E11.22", "Type 2 diabetes mellitus with diabetic chronic kidney disease", "Endocrine diseases", "Diabetes"),
            ICD10Code("J44.1", "Chronic obstructive pulmonary disease with (acute) exacerbation", "Respiratory diseases", "COPD"),
            ICD10Code("N18.3", "Chronic kidney disease, stage 3 (moderate)", "Genitourinary diseases", "Renal disorders"),
            ICD10Code("I73.9", "Peripheral vascular disease, unspecified", "Circulatory diseases", "Peripheral vascular disease"),
            ICD10Code("K76.0", "Fatty (change of) liver, not elsewhere classified", "Digestive diseases", "Liver disorders"),
            ICD10Code("E55.9", "Vitamin D deficiency, unspecified", "Endocrine diseases", "Vitamin deficiencies"),
            ICD10Code("D68.9", "Coagulation defect, unspecified", "Blood diseases", "Coagulation disorders"),
        ]
        
        return codes
    
    def validate_code(self, code: str) -> bool:
        """
        Validate if an ICD-10 code exists in the database.
        
        Args:
            code: ICD-10 code to validate (e.g., "J06.9")
        
        Returns:
            True if code is valid, False otherwise
        """
        is_valid = code in self.code_index
        logger.debug(f"Validating ICD-10 code {code}: {is_valid}")
        return is_valid
    
    def get_code_description(self, code: str) -> Optional[str]:
        """
        Get description for an ICD-10 code.
        
        Args:
            code: ICD-10 code
        
        Returns:
            Code description or None if code not found
        """
        icd_code = self.code_index.get(code)
        if icd_code:
            return icd_code.description
        return None
    
    def search_codes(
        self,
        query: str,
        max_results: int = 10
    ) -> List[ICD10Code]:
        """
        Search ICD-10 codes by diagnosis or procedure description.
        
        Args:
            query: Search query (diagnosis or procedure name)
            max_results: Maximum number of results to return
        
        Returns:
            List of matching ICD10Code objects
        """
        query_lower = query.lower()
        matches = []
        
        for code in self.codes:
            # Search in description, category, and subcategory
            if (query_lower in code.description.lower() or
                query_lower in code.category.lower() or
                query_lower in code.subcategory.lower()):
                matches.append(code)
            
            if len(matches) >= max_results:
                break
        
        logger.info(f"Found {len(matches)} codes matching query: {query}")
        return matches
    
    def get_codes_by_category(self, category: str) -> List[ICD10Code]:
        """
        Get all codes in a specific category.
        
        Args:
            category: Category name
        
        Returns:
            List of ICD10Code objects in the category
        """
        return [code for code in self.codes if code.category.lower() == category.lower()]
    
    def validate_codes(self, codes: List[str]) -> Dict[str, bool]:
        """
        Validate multiple ICD-10 codes.
        
        Args:
            codes: List of ICD-10 codes to validate
        
        Returns:
            Dictionary mapping each code to its validation status
        """
        return {code: self.validate_code(code) for code in codes}
    
    def suggest_codes(
        self,
        diagnosis: Optional[str] = None,
        symptoms: Optional[List[str]] = None,
        max_suggestions: int = 5
    ) -> List[ICD10Code]:
        """
        Suggest ICD-10 codes based on diagnosis and symptoms.
        
        Args:
            diagnosis: Primary diagnosis text
            symptoms: List of symptoms
            max_suggestions: Maximum number of suggestions
        
        Returns:
            List of suggested ICD10Code objects
        """
        suggestions = []
        
        # Search by diagnosis
        if diagnosis:
            suggestions.extend(self.search_codes(diagnosis, max_results=max_suggestions))
        
        # Search by symptoms if we need more suggestions
        if symptoms and len(suggestions) < max_suggestions:
            for symptom in symptoms:
                if len(suggestions) >= max_suggestions:
                    break
                symptom_matches = self.search_codes(symptom, max_results=2)
                for match in symptom_matches:
                    if match not in suggestions:
                        suggestions.append(match)
                        if len(suggestions) >= max_suggestions:
                            break
        
        return suggestions[:max_suggestions]
