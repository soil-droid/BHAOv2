"""
Encryption Utility (Mock for Prototype)

Provides basic encryption/decryption wrapper for sensitive data.
In production, this should use AWS KMS for key management.

Requirements: 5.2 - End-to-end data encryption
"""

import base64
import os
from typing import Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class EncryptionService:
    """
    Basic encryption service for prototype
    
    Note: This is a simplified implementation for prototype purposes.
    Production systems should use AWS KMS for key management and encryption.
    """
    
    def __init__(self, encryption_key: Optional[str] = None):
        """
        Initialize encryption service
        
        Args:
            encryption_key: Base64-encoded encryption key (default: from env var)
        """
        if encryption_key is None:
            encryption_key = os.getenv('ENCRYPTION_KEY')
        
        if not encryption_key:
            raise ValueError(
                "Encryption key not provided. Set ENCRYPTION_KEY environment variable "
                "or pass encryption_key parameter."
            )
        
        # Validate and use the key
        try:
            self.key = encryption_key.encode() if isinstance(encryption_key, str) else encryption_key
            self.cipher = Fernet(self.key)
        except Exception as e:
            raise ValueError(f"Invalid encryption key format: {e}")
    
    def encrypt_data(self, plaintext: str) -> str:
        """
        Encrypt plaintext data
        
        Args:
            plaintext: Data to encrypt
        
        Returns:
            Base64-encoded encrypted data
        
        Example:
            >>> service = EncryptionService()
            >>> encrypted = service.encrypt_data("sensitive patient data")
            >>> print(encrypted)
            'gAAAAABh...'
        """
        if not plaintext:
            return ""
        
        plaintext_bytes = plaintext.encode('utf-8')
        encrypted_bytes = self.cipher.encrypt(plaintext_bytes)
        return encrypted_bytes.decode('utf-8')
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """
        Decrypt encrypted data
        
        Args:
            encrypted_data: Base64-encoded encrypted data
        
        Returns:
            Decrypted plaintext
        
        Example:
            >>> service = EncryptionService()
            >>> decrypted = service.decrypt_data(encrypted)
            >>> print(decrypted)
            'sensitive patient data'
        """
        if not encrypted_data:
            return ""
        
        encrypted_bytes = encrypted_data.encode('utf-8')
        decrypted_bytes = self.cipher.decrypt(encrypted_bytes)
        return decrypted_bytes.decode('utf-8')
    
    def encrypt_bytes(self, plaintext_bytes: bytes) -> bytes:
        """
        Encrypt binary data
        
        Args:
            plaintext_bytes: Binary data to encrypt
        
        Returns:
            Encrypted binary data
        """
        return self.cipher.encrypt(plaintext_bytes)
    
    def decrypt_bytes(self, encrypted_bytes: bytes) -> bytes:
        """
        Decrypt binary data
        
        Args:
            encrypted_bytes: Encrypted binary data
        
        Returns:
            Decrypted binary data
        """
        return self.cipher.decrypt(encrypted_bytes)
    
    @staticmethod
    def generate_key() -> str:
        """
        Generate a new encryption key
        
        Returns:
            Base64-encoded encryption key suitable for Fernet
        
        Example:
            >>> key = EncryptionService.generate_key()
            >>> print(key)
            'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx='
        """
        return Fernet.generate_key().decode('utf-8')
    
    @staticmethod
    def derive_key_from_password(password: str, salt: Optional[bytes] = None) -> tuple[str, bytes]:
        """
        Derive an encryption key from a password using PBKDF2
        
        Args:
            password: Password to derive key from
            salt: Salt for key derivation (generated if not provided)
        
        Returns:
            Tuple of (base64-encoded key, salt)
        
        Example:
            >>> key, salt = EncryptionService.derive_key_from_password("my-secret-password")
            >>> # Store salt securely for later key derivation
        """
        if salt is None:
            salt = os.urandom(16)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key.decode('utf-8'), salt


class FieldEncryptor:
    """
    Helper class for encrypting specific fields in data structures
    """
    
    def __init__(self, encryption_service: EncryptionService):
        self.encryption_service = encryption_service
    
    def encrypt_fields(self, data: dict, fields_to_encrypt: list[str]) -> dict:
        """
        Encrypt specific fields in a dictionary
        
        Args:
            data: Dictionary containing data
            fields_to_encrypt: List of field names to encrypt
        
        Returns:
            Dictionary with specified fields encrypted
        
        Example:
            >>> encryptor = FieldEncryptor(service)
            >>> patient = {"name": "John", "abha_id": "12-3456-7890-1234"}
            >>> encrypted = encryptor.encrypt_fields(patient, ["abha_id"])
        """
        encrypted_data = data.copy()
        
        for field in fields_to_encrypt:
            if field in encrypted_data and encrypted_data[field]:
                value = str(encrypted_data[field])
                encrypted_data[field] = self.encryption_service.encrypt_data(value)
        
        return encrypted_data
    
    def decrypt_fields(self, data: dict, fields_to_decrypt: list[str]) -> dict:
        """
        Decrypt specific fields in a dictionary
        
        Args:
            data: Dictionary containing encrypted data
            fields_to_decrypt: List of field names to decrypt
        
        Returns:
            Dictionary with specified fields decrypted
        """
        decrypted_data = data.copy()
        
        for field in fields_to_decrypt:
            if field in decrypted_data and decrypted_data[field]:
                encrypted_value = decrypted_data[field]
                decrypted_data[field] = self.encryption_service.decrypt_data(encrypted_value)
        
        return decrypted_data


# Convenience functions
_default_service: Optional[EncryptionService] = None


def get_encryption_service() -> EncryptionService:
    """
    Get or create default encryption service instance
    
    Returns:
        Shared EncryptionService instance
    """
    global _default_service
    if _default_service is None:
        _default_service = EncryptionService()
    return _default_service


def encrypt_data(plaintext: str) -> str:
    """
    Encrypt data using default encryption service
    
    Args:
        plaintext: Data to encrypt
    
    Returns:
        Encrypted data
    """
    service = get_encryption_service()
    return service.encrypt_data(plaintext)


def decrypt_data(encrypted_data: str) -> str:
    """
    Decrypt data using default encryption service
    
    Args:
        encrypted_data: Encrypted data
    
    Returns:
        Decrypted plaintext
    """
    service = get_encryption_service()
    return service.decrypt_data(encrypted_data)


def generate_key() -> str:
    """
    Generate a new encryption key
    
    Returns:
        Base64-encoded encryption key
    """
    return EncryptionService.generate_key()
