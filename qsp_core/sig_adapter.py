# MIT License © 2025 Motohiro Suzuki
from __future__ import annotations

import base64
from dataclasses import dataclass
from typing import Optional, Literal

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

SigMode = Literal["HMAC_DEMO", "SIG_DEMO"]

@dataclass
class SigContext:
    # Default: Ed25519 demo keys (runs everywhere with cryptography)
    priv: Optional[Ed25519PrivateKey]
    pub: Ed25519PublicKey

    @staticmethod
    def new_demo() -> "SigContext":
        priv = Ed25519PrivateKey.generate()
        pub = priv.public_key()
        return SigContext(priv=priv, pub=pub)

    def pub_b64(self) -> str:
        # raw 32-byte public key
        raw = self.pub.public_bytes_raw()
        return base64.b64encode(raw).decode("ascii")

    @staticmethod
    def pub_from_b64(b64: str) -> Ed25519PublicKey:
        raw = base64.b64decode(b64.encode("ascii"))
        return Ed25519PublicKey.from_public_bytes(raw)

def sign_demo(priv: Ed25519PrivateKey, msg: bytes) -> str:
    sig = priv.sign(msg)
    return base64.b64encode(sig).decode("ascii")

def verify_demo(pub: Ed25519PublicKey, msg: bytes, sig_b64: str) -> None:
    sig = base64.b64decode(sig_b64.encode("ascii"))
    pub.verify(sig, msg)
