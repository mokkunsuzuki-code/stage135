# MIT License © 2025 Motohiro Suzuki
from __future__ import annotations

from dataclasses import dataclass

@dataclass
class EpochKeys:
    epoch: int
    aead_key: bytes   # 32 bytes
    mac_key: bytes    # 32 bytes
