"""
Crypto Module - Secrets Encryption at Rest using Fernet
Provides transparent symmetric encryption & decryption for API keys, bot tokens, and sensitive credentials.
"""

import os
import base64
import logging
from typing import Optional
from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

# Prefix to identify encrypted strings
ENCRYPTED_PREFIX = "enc:v1:"

_fernet_instance: Optional[Fernet] = None


def get_encryption_key() -> bytes:
    """
    Retrieves or generates a 32-byte url-safe base64-encoded key for Fernet.
    Priority:
      1. AGENT_OS_ENCRYPTION_KEY environment variable
      2. File .encryption_key at project root
      3. Auto-generated and persisted to .encryption_key (non-production writable FS only)
    """
    is_prod = os.getenv("ENVIRONMENT", "development").strip().lower() in ("production", "prod")
    env_key = os.getenv("AGENT_OS_ENCRYPTION_KEY") or os.getenv("FERNET_KEY")
    if env_key:
        try:
            key_bytes = env_key.strip().encode("utf-8")
            # Validate Fernet key format
            Fernet(key_bytes)
            return key_bytes
        except Exception as e:
            if is_prod:
                raise RuntimeError(f"CRITICAL SECURITY ERROR: Invalid AGENT_OS_ENCRYPTION_KEY/FERNET_KEY in production: {e}") from e
            logger.warning(f"Invalid AGENT_OS_ENCRYPTION_KEY in env ({e}), falling back to keyfile.")

    # Check keyfile at project root
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    keyfile_path = os.path.join(project_root, ".encryption_key")

    if os.path.exists(keyfile_path):
        try:
            with open(keyfile_path, "rb") as f:
                key_bytes = f.read().strip()
                if key_bytes:
                    Fernet(key_bytes)
                    return key_bytes
        except Exception as e:
            if is_prod:
                raise RuntimeError(f"CRITICAL SECURITY ERROR: Failed to read valid encryption keyfile in production: {e}") from e
            logger.warning(f"Failed to read keyfile ({e}), generating a new one.")

    if is_prod:
        raise RuntimeError(
            "CRITICAL SECURITY ERROR: AGENT_OS_ENCRYPTION_KEY (or FERNET_KEY) must be configured in production!"
        )

    # Generate new key and save to keyfile
    new_key = Fernet.generate_key()
    try:
        with open(keyfile_path, "wb") as f:
            f.write(new_key)
        # Set file permissions to user read/write only (chmod 600)
        os.chmod(keyfile_path, 0o600)
    except Exception as e:
        raise RuntimeError(
            f"CRITICAL SECURITY ERROR: Cannot persist encryption key to {keyfile_path} and no env key is set: {e}"
        ) from e

    return new_key


def _get_fernet() -> Fernet:
    global _fernet_instance
    if _fernet_instance is None:
        key = get_encryption_key()
        _fernet_instance = Fernet(key)
    return _fernet_instance


def is_encrypted(val: str) -> bool:
    """Checks if the string starts with the encryption prefix."""
    return isinstance(val, str) and val.startswith(ENCRYPTED_PREFIX)


def encrypt_secret(plaintext: Optional[str]) -> str:
    """
    Encrypts a plaintext secret.
    If already encrypted or empty/None, returns it as-is.
    """
    if not plaintext or not isinstance(plaintext, str):
        return ""
    plaintext_str = plaintext.strip()
    if not plaintext_str:
        return ""
    if is_encrypted(plaintext_str):
        return plaintext_str

    try:
        fernet = _get_fernet()
        encrypted_bytes = fernet.encrypt(plaintext_str.encode("utf-8"))
        return f"{ENCRYPTED_PREFIX}{encrypted_bytes.decode('utf-8')}"
    except Exception as e:
        logger.error(f"Encryption failed: {e}")
        raise RuntimeError(f"Secret encryption failed: {e}") from e


def decrypt_secret(ciphertext: Optional[str]) -> str:
    """
    Decrypts a ciphertext secret.
    If not encrypted (e.g. legacy plain text) or empty/None, returns the original text.
    """
    if not ciphertext or not isinstance(ciphertext, str):
        return ""
    ciphertext_str = ciphertext.strip()
    if not ciphertext_str:
        return ""
    if not is_encrypted(ciphertext_str):
        # Backward compatibility with unencrypted secrets
        return ciphertext_str

    token = ciphertext_str[len(ENCRYPTED_PREFIX):]
    try:
        fernet = _get_fernet()
        decrypted_bytes = fernet.decrypt(token.encode("utf-8"))
        return decrypted_bytes.decode("utf-8")
    except InvalidToken:
        logger.error("Failed to decrypt secret: Invalid token or wrong encryption key.")
        return ""
    except Exception as e:
        logger.error(f"Decryption error: {e}")
        return ""
