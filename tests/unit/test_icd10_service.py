"""
Unit tests for ICD-10 code service.

Tests code validation, search, and suggestion functionality.
"""

import pytest
from src.services.icd10_service import ICD10Service, ICD10Code


class TestICD10Service:
    """Test suite for ICD10Service."""
    
    @pytest.fixture
    def icd10_service(self):
        """Create ICD10Service instance for testing."""
        return ICD10Service()
    
    def test_initialization(self, icd10_service):
        """Test service initializes with code database."""
        assert len(icd10_service.codes) >= 100
        assert len(icd10_service.code_index) >= 100
    
    def test_validate_code_valid(self, icd10_service):
        """Test validation of valid ICD-10 codes."""
        # Test common valid codes
        assert icd10_service.validate_code("J06.9") is True
        assert icd10_service.validate_code("E11.9") is True
        assert icd10_service.validate_code("I10") is True
        assert icd10_service.validate_code("R50.9") is True
    
    def test_validate_code_invalid(self, icd10_service):
        """Test validation of invalid ICD-10 codes."""
        assert icd10_service.validate_code("INVALID") is False
        assert icd10_service.validate_code("Z99.999") is False
        assert icd10_service.validate_code("") is False
    
    def test_get_code_description_valid(self, icd10_service):
        """Test getting description for valid codes."""
        desc = icd10_service.get_code_description("J06.9")
        assert desc is not None
        assert "upper respiratory" in desc.lower()
        
        desc = icd10_service.get_code_description("E11.9")
        assert desc is not None
        assert "diabetes" in desc.lower()
    
    def test_get_code_description_invalid(self, icd10_service):
        """Test getting description for invalid codes."""
        desc = icd10_service.get_code_description("INVALID")
        assert desc is None
    
    def test_search_codes_by_diagnosis(self, icd10_service):
        """Test searching codes by diagnosis."""
        # Search for diabetes
        results = icd10_service.search_codes("diabetes")
        assert len(results) > 0
        assert any("diabetes" in code.description.lower() for code in results)
        
        # Search for hypertension
        results = icd10_service.search_codes("hypertension")
        assert len(results) > 0
        assert any("hypertension" in code.description.lower() for code in results)
    
    def test_search_codes_by_symptom(self, icd10_service):
        """Test searching codes by symptom."""
        # Search for fever
        results = icd10_service.search_codes("fever")
        assert len(results) > 0
        
        # Search for cough
        results = icd10_service.search_codes("cough")
        assert len(results) > 0
    
    def test_search_codes_max_results(self, icd10_service):
        """Test search respects max_results parameter."""
        results = icd10_service.search_codes("pain", max_results=3)
        assert len(results) <= 3
    
    def test_search_codes_no_results(self, icd10_service):
        """Test search with no matching results."""
        results = icd10_service.search_codes("xyzabc123nonexistent")
        assert len(results) == 0
    
    def test_get_codes_by_category(self, icd10_service):
        """Test getting codes by category."""
        respiratory = icd10_service.get_codes_by_category("Respiratory diseases")
        assert len(respiratory) > 0
        assert all(code.category == "Respiratory diseases" for code in respiratory)
        
        endocrine = icd10_service.get_codes_by_category("Endocrine diseases")
        assert len(endocrine) > 0
        assert all(code.category == "Endocrine diseases" for code in endocrine)
    
    def test_validate_codes_multiple(self, icd10_service):
        """Test validating multiple codes at once."""
        codes = ["J06.9", "E11.9", "INVALID", "I10"]
        results = icd10_service.validate_codes(codes)
        
        assert results["J06.9"] is True
        assert results["E11.9"] is True
        assert results["INVALID"] is False
        assert results["I10"] is True
    
    def test_suggest_codes_by_diagnosis(self, icd10_service):
        """Test code suggestions based on diagnosis."""
        suggestions = icd10_service.suggest_codes(
            diagnosis="upper respiratory infection",
            max_suggestions=5
        )
        assert len(suggestions) > 0
        assert len(suggestions) <= 5
    
    def test_suggest_codes_by_symptoms(self, icd10_service):
        """Test code suggestions based on symptoms."""
        suggestions = icd10_service.suggest_codes(
            symptoms=["fever", "cough", "fatigue"],
            max_suggestions=5
        )
        assert len(suggestions) > 0
        assert len(suggestions) <= 5
    
    def test_suggest_codes_combined(self, icd10_service):
        """Test code suggestions with both diagnosis and symptoms."""
        suggestions = icd10_service.suggest_codes(
            diagnosis="diabetes",
            symptoms=["fatigue", "thirst"],
            max_suggestions=5
        )
        assert len(suggestions) > 0
        assert len(suggestions) <= 5
    
    def test_icd10_code_structure(self, icd10_service):
        """Test ICD10Code data structure."""
        code = icd10_service.code_index.get("J06.9")
        assert code is not None
        assert isinstance(code, ICD10Code)
        assert code.code == "J06.9"
        assert len(code.description) > 0
        assert len(code.category) > 0
        assert len(code.subcategory) > 0
    
    def test_common_codes_present(self, icd10_service):
        """Test that common medical codes are present."""
        common_codes = [
            "J06.9",  # Upper respiratory infection
            "E11.9",  # Type 2 diabetes
            "I10",    # Hypertension
            "R50.9",  # Fever
            "R05",    # Cough
            "J18.9",  # Pneumonia
            "K21.9",  # GERD
            "M54.5",  # Low back pain
        ]
        
        for code in common_codes:
            assert icd10_service.validate_code(code), f"Common code {code} not found"
    
    def test_search_case_insensitive(self, icd10_service):
        """Test that search is case-insensitive."""
        results_lower = icd10_service.search_codes("diabetes")
        results_upper = icd10_service.search_codes("DIABETES")
        results_mixed = icd10_service.search_codes("DiAbEtEs")
        
        assert len(results_lower) > 0
        assert len(results_upper) > 0
        assert len(results_mixed) > 0
