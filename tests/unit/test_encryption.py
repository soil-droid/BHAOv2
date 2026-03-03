"""
Unit tests for encryption utility

Tests Requirements: 5.2 - End-to-end data encryption
"""

import os
import pytest
from src.security.encryption import (
    EncryptionService,
    FieldEncryptor,
    generate_key,
)


class TestEncryptionService:
    """Test encryption service functionality"""
    
    @pytest.fixture
    def encryption_key(self):
        """Generate a test encryption key"""
        return EncryptionService.generate_key()
    
    @pytest.fixture
    def service(self, encryption_key):
        """Create encryption service instance"""
        return EncryptionService(encryption_key)
    
    def test_encrypt_decrypt_string(self, service):
        """Test basic string encryption and decryption"""
        plaintext = "sensitive patient data"
        
        encrypted = service.encrypt_data(plaintext)
        decrypted = service.decrypt_data(encrypted)
        
        assert encrypted != plaintext
        assert decrypted == plaintext
    
    def test_encrypt_decrypt_bytes(self, service):
        """Test binary data encryption and decryption"""
        plaintext_bytes = b"binary patient data"
        
        encrypted = service.encrypt_bytes(plaintext_bytes)
        decrypted = service.decrypt_bytes(encrypted)
        
        assert encrypted != plaintext_bytes
        assert decrypted == plaintext_bytes
    
    def test_encrypt_empty_string(self, service):
        """Test encryption of empty string"""
        encrypted = service.encrypt_data("")
        
        assert encrypted == ""
    
    def test_decrypt_empty_string(self, service):
        """Test decryption of empty string"""
        decrypted = service.decrypt_data("")
        
        assert decrypted == ""
    
    def test_different_encryptions_produce_different_ciphertexts(self, service):
        """Test that same plaintext produces different ciphertexts (due to IV)"""
        plaintext = "test data"
        
        encrypted1 = service.encrypt_data(plaintext)
        encrypted2 = service.encrypt_data(plaintext)
        
        # Ciphertexts should be different due to random IV
        assert encrypted1 != encrypted2
        
        # But both should decrypt to same plaintext
        assert service.decrypt_data(encrypted1) == plaintext
        assert service.decrypt_data(encrypted2) == plaintext
    
    def test_invalid_key_raises_error(self):
        """Test that invalid key raises error"""
        with pytest.raises(ValueError):
            EncryptionService("invalid-key")
    
    def test_missing_key_raises_error(self, monkeypatch):
        """Test that missing key raises error"""
        monkeypatch.delenv('ENCRYPTION_KEY', raising=False)
        
        with pytest.raises(ValueError, match="Encryption key not provided"):
            EncryptionService()
    
    def test_decrypt_with_wrong_key_raises_error(self, encryption_key):
        """Test that decryption with wrong key raises error"""
        service1 = EncryptionService(encryption_key)
        service2 = EncryptionService(EncryptionService.generate_key())
        
        encrypted = service1.encrypt_data("test data")
        
        with pytest.raises(Exception):
            service2.decrypt_data(encrypted)
    
    def test_generate_key(self):
        """Test key generation"""
        key = EncryptionService.generate_key()
        
        assert isinstance(key, str)
        assert len(key) > 0
        
        # Should be able to create service with generated key
        service = EncryptionService(key)
        assert service is not None
    
    def test_derive_key_from_password(self):
        """Test key derivation from password"""
        password = "my-secure-password"
        
        key1, salt1 = EncryptionService.derive_key_from_password(password)
        key2, salt2 = EncryptionService.derive_key_from_password(password, salt1)
        
        # Same password and salt should produce same key
        assert key1 == key2
        
        # Different salt should produce different key
        key3, salt3 = EncryptionService.derive_key_from_password(password)
        assert key1 != key3
        assert salt1 != salt3


class TestFieldEncryptor:
    """Test field-level encryption functionality"""
    
    @pytest.fixture
    def service(self):
        """Create encryption service"""
        key = EncryptionService.generate_key()
        return EncryptionService(key)
    
    @pytest.fixture
    def encryptor(self, service):
        """Create field encryptor"""
        return FieldEncryptor(service)
    
    def test_encrypt_single_field(self, encryptor):
        """Test encrypting a single field"""
        data = {
            "name": "John Doe",
            "abha_id": "12-3456-7890-1234",
            "age": 35
        }
        
        encrypted = encryptor.encrypt_fields(data, ["abha_id"])
        
        assert encrypted["name"] == "John Doe"
        assert encrypted["age"] == 35
        assert encrypted["abha_id"] != "12-3456-7890-1234"
    
    def test_encrypt_multiple_fields(self, encryptor):
        """Test encrypting multiple fields"""
        data = {
            "name": "John Doe",
            "abha_id": "12-3456-7890-1234",
            "phone": "9876543210"
        }
        
        encrypted = encryptor.encrypt_fields(data, ["abha_id", "phone"])
        
        assert encrypted["name"] == "John Doe"
        assert encrypted["abha_id"] != "12-3456-7890-1234"
        assert encrypted["phone"] != "9876543210"
    
    def test_decrypt_fields(self, encryptor):
        """Test decrypting fields"""
        data = {
            "name": "John Doe",
            "abha_id": "12-3456-7890-1234",
        }
        
        encrypted = encryptor.encrypt_fields(data, ["abha_id"])
        decrypted = encryptor.decrypt_fields(encrypted, ["abha_id"])
        
        assert decrypted["abha_id"] == "12-3456-7890-1234"
    
    def test_encrypt_nonexistent_field(self, encryptor):
        """Test encrypting field that doesn't exist"""
        data = {"name": "John Doe"}
        
        encrypted = encryptor.encrypt_fields(data, ["abha_id"])
        
        assert encrypted == data
    
    def test_encrypt_none_value(self, encryptor):
        """Test encrypting None value"""
        data = {"name": "John Doe", "abha_id": None}
        
        encrypted = encryptor.encrypt_fields(data, ["abha_id"])
        
        assert encrypted["abha_id"] is None
    
    def test_encrypt_numeric_field(self, encryptor):
        """Test encrypting numeric field (converted to string)"""
        data = {"patient_id": 12345}
        
        encrypted = encryptor.encrypt_fields(data, ["patient_id"])
        decrypted = encryptor.decrypt_fields(encrypted, ["patient_id"])
        
        assert decrypted["patient_id"] == "12345"


class TestIntegration:
    """Integration tests for encryption workflow"""
    
    def test_full_encryption_workflow(self):
        """Test complete encryption workflow"""
        # Generate key
        key = generate_key()
        
        # Create service
        service = EncryptionService(key)
        
        # Encrypt data
        plaintext = "sensitive patient information"
        encrypted = service.encrypt_data(plaintext)
        
        # Decrypt data
        decrypted = service.decrypt_data(encrypted)
        
        assert decrypted == plaintext
    
    def test_field_encryption_workflow(self):
        """Test field encryption workflow"""
        key = generate_key()
        service = EncryptionService(key)
        encryptor = FieldEncryptor(service)
        
        # Original patient data
        patient = {
            "patient_id": "pat_123",
            "name": "Rajesh Kumar",
            "abha_id": "12-3456-7890-1234",
            "phone": "9876543210",
            "age": 45
        }
        
        # Encrypt sensitive fields
        encrypted_patient = encryptor.encrypt_fields(
            patient,
            ["abha_id", "phone"]
        )
        
        # Verify non-sensitive fields unchanged
        assert encrypted_patient["patient_id"] == "pat_123"
        assert encrypted_patient["name"] == "Rajesh Kumar"
        assert encrypted_patient["age"] == 45
        
        # Verify sensitive fields encrypted
        assert encrypted_patient["abha_id"] != "12-3456-7890-1234"
        assert encrypted_patient["phone"] != "9876543210"
        
        # Decrypt sensitive fields
        decrypted_patient = encryptor.decrypt_fields(
            encrypted_patient,
            ["abha_id", "phone"]
        )
        
        # Verify decryption successful
        assert decrypted_patient["abha_id"] == "12-3456-7890-1234"
        assert decrypted_patient["phone"] == "9876543210"
