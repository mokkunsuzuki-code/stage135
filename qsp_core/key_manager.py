# MIT License © 2025 Motohiro Suzuki
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Optional

from .hkdf import hkdf_sha256


@dataclass
class KeyMaterial:
    enc_c2s: bytes
    mac_c2s: bytes
    enc_s2c: bytes
    mac_s2c: bytes


def _derive_epoch_secret(master_secret: bytes, epoch: int) -> bytes:
    # epochごとに必ず同じ方法で導出（ズレ防止）
    return hkdf_sha256(
        ikm=master_secret,
        salt=f"QSP|EPOCH|{epoch}".encode("utf-8"),
        info=b"QSP|EPOCH_SECRET",
        length=32,
    )


def _derive_keys(epoch_secret: bytes, epoch: int) -> KeyMaterial:
    salt = f"QSP|KEYS|{epoch}".encode("utf-8")
    enc_c2s = hkdf_sha256(epoch_secret, salt=salt, info=b"enc|c2s", length=32)
    mac_c2s = hkdf_sha256(epoch_secret, salt=salt, info=b"mac|c2s", length=32)
    enc_s2c = hkdf_sha256(epoch_secret, salt=salt, info=b"enc|s2c", length=32)
    mac_s2c = hkdf_sha256(epoch_secret, salt=salt, info=b"mac|s2c", length=32)
    return KeyMaterial(enc_c2s, mac_c2s, enc_s2c, mac_s2c)


def _next_epoch_secret(current_epoch_secret: bytes, rekey_seed: bytes) -> bytes:
    # Rekeyで「次のepoch秘密」を決める（クライアント/サーバで必ず一致する）
    return hkdf_sha256(
        ikm=current_epoch_secret,
        salt=rekey_seed,
        info=b"QSP|REKEY|NEXT_EPOCH_SECRET",
        length=32,
    )


class KeyManager:
    """
    Stage135 Rekey 安定化版

    重要ルール：
    - REKEY / REKEY_ACK は「旧epoch鍵」で保護して送受信する（MAC/AEADとも）
    - Client は REKEY_ACK 受領後に commit(epoch+1)
    - Server は REKEY_ACK 送信直後に commit(epoch+1)
    """

    def __init__(self, master_secret: bytes) -> None:
        self._master = master_secret
        self._epoch = 1
        self._epoch_secret = _derive_epoch_secret(self._master, self._epoch)
        self._keys = _derive_keys(self._epoch_secret, self._epoch)

        self._pending_secret: Optional[bytes] = None
        self._pending_seed_hash: Optional[bytes] = None

    @property
    def epoch(self) -> int:
        return self._epoch

    def keys(self) -> KeyMaterial:
        return self._keys

    def keys_for_direction(self, *, is_client: bool, outbound: bool) -> tuple[bytes, bytes]:
        """
        returns (enc_key, mac_key)
        is_client=True:
          outbound=True  -> c2s
          outbound=False -> s2c
        is_client=False:
          outbound=True  -> s2c
          outbound=False -> c2s
        """
        k = self._keys
        if is_client:
            return (k.enc_c2s, k.mac_c2s) if outbound else (k.enc_s2c, k.mac_s2c)
        else:
            return (k.enc_s2c, k.mac_s2c) if outbound else (k.enc_c2s, k.mac_c2s)

    # ----- Rekey flow -----

    def begin_rekey_as_client(self, rekey_seed: bytes) -> bytes:
        """
        Client: seed生成→pendingを作る
        返り値: seed_hash（ACK照合用）
        """
        nxt = _next_epoch_secret(self._epoch_secret, rekey_seed)
        self._pending_secret = nxt
        self._pending_seed_hash = hashlib.sha256(rekey_seed).digest()
        return self._pending_seed_hash

    def accept_rekey_as_server(self, rekey_seed: bytes) -> bytes:
        """
        Server: REKEY受領→pendingを作る
        返り値: seed_hash（ACKに入れる）
        """
        nxt = _next_epoch_secret(self._epoch_secret, rekey_seed)
        self._pending_secret = nxt
        self._pending_seed_hash = hashlib.sha256(rekey_seed).digest()
        return self._pending_seed_hash

    def commit_rekey(self, seed_hash: bytes) -> None:
        """
        ACKが確認できたので epoch を進める
        """
        if self._pending_secret is None or self._pending_seed_hash is None:
            raise RuntimeError("no pending rekey")
        if seed_hash != self._pending_seed_hash:
            raise RuntimeError("rekey ack mismatch")

        self._epoch += 1
        self._epoch_secret = self._pending_secret
        self._keys = _derive_keys(self._epoch_secret, self._epoch)

        self._pending_secret = None
        self._pending_seed_hash = None
