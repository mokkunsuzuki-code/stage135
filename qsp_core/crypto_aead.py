# MIT License © 2025 Motohiro Suzuki
from __future__ import annotations

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def aead_encrypt(key: bytes, plaintext: bytes, *, aad: bytes) -> bytes:
    """
    AES-GCM encryption
    return: nonce || ciphertext
    """
    if len(key) != 32:
        raise ValueError("AES-256 key required")

    nonce = b"\x00" * 12  # Stage135: fixed nonce (learning purpose)
    aesgcm = AESGCM(key)
    ct = aesgcm.encrypt(nonce, plaintext, aad)
    return nonce + ct


def aead_decrypt(key: bytes, data: bytes, *, aad: bytes) -> bytes:
    """
    AES-GCM decryption
    input: nonce || ciphertext
    """
    if len(key) != 32:
        raise ValueError("AES-256 key required")

    nonce = data[:12]
    ct = data[12:]
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ct, aad)
