# MIT License © 2025 Motohiro Suzuki
from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass
from typing import Optional

from transport.message_frame import (
    FrameType,
    QSPFrameHeader,
    encode_frame,
    read_exact_frame_from_stream,
)

from qsp_core.key_switch import choose_key_material  # stage135の設計に合わせて存在する想定


@dataclass
class ClientSession:
    session_id: str
    epoch: int
    sig_mode: str


class QSPClientAsync:
    def __init__(self, host: str = "127.0.0.1", port: int = 9033) -> None:
        self.host = host
        self.port = port
        self.reader: Optional[asyncio.StreamReader] = None
        self.writer: Optional[asyncio.StreamWriter] = None

        self.session: Optional[ClientSession] = None
        self.seq = 0
        self.epoch = 1

    async def connect(self) -> None:
        self.reader, self.writer = await asyncio.open_connection(self.host, self.port)

        # HELLO
        hello_obj = {
            "t": "hello",
            "ts": time.time(),
            # Stage135/134系に合わせて：署名方式や鍵素材の選択結果などを載せる
            "sig_mode": "HMAC_DEMO",
        }
        payload = json.dumps(hello_obj).encode("utf-8")
        hdr = QSPFrameHeader(
            frame_type=FrameType.HELLO,
            stream_id=0,
            seq=0,
            epoch=0,
            flags=0,
            length=len(payload),
        )
        self._send_raw(hdr, payload)

        # HELLO_ACK待ち
        rh, rp = await read_exact_frame_from_stream(self.reader)
        if rh.frame_type != FrameType.HELLO_ACK:
            raise RuntimeError(f"expected HELLO_ACK got {rh.frame_type}")

        ack = json.loads(rp.decode("utf-8"))
        self.session = ClientSession(
            session_id=str(ack.get("session_id", "")),
            epoch=int(ack.get("epoch", 1)),
            sig_mode=str(ack.get("sig_mode", "HMAC_DEMO")),
        )
        self.epoch = self.session.epoch
        self.seq = 0

        print(f"[ST135][CLIENT][INFO] Connected to {self.host}:{self.port} sig_mode={self.session.sig_mode}")
        print(f"[ST135][CLIENT][INFO] Handshake OK session_id={self.session.session_id} epoch={self.epoch}")

    async def close(self) -> None:
        if self.writer is None:
            return
        try:
            payload = b""
            hdr = QSPFrameHeader(
                frame_type=FrameType.CLOSE,
                stream_id=0,
                seq=self._next_seq(),
                epoch=self.epoch,
                flags=0,
                length=0,
            )
            self._send_raw(hdr, payload)
        finally:
            self.writer.close()
            await self.writer.wait_closed()

    async def send_text(self, text: str, stream_id: int = 1) -> None:
        if self.writer is None:
            raise RuntimeError("not connected")

        # 「三位一体」側：鍵素材を選んでAEADへ…等は stage135の qsp_core 側で実装する想定
        _ = choose_key_material(epoch=self.epoch)

        payload = text.encode("utf-8")
        hdr = QSPFrameHeader(
            frame_type=FrameType.TEXT,
            stream_id=stream_id,
            seq=self._next_seq(),
            epoch=self.epoch,
            flags=0,
            length=len(payload),
        )
        self._send_raw(hdr, payload)

    async def rekey(self) -> None:
        if self.writer is None or self.reader is None:
            raise RuntimeError("not connected")

        payload = json.dumps({"t": "rekey"}).encode("utf-8")
        hdr = QSPFrameHeader(
            frame_type=FrameType.REKEY,
            stream_id=0,
            seq=self._next_seq(),
            epoch=self.epoch,
            flags=0,
            length=len(payload),
        )
        self._send_raw(hdr, payload)

        # REKEY_ACK待ち
        rh, rp = await read_exact_frame_from_stream(self.reader)
        if rh.frame_type != FrameType.REKEY_ACK:
            raise RuntimeError(f"expected REKEY_ACK got {rh.frame_type}")
        ack = json.loads(rp.decode("utf-8"))
        new_epoch = int(ack.get("epoch", self.epoch + 1))
        self.epoch = new_epoch
        self.seq = 0
        print(f"[ST135][CLIENT][INFO] REKEY OK epoch={self.epoch}")

    def _next_seq(self) -> int:
        self.seq += 1
        return self.seq

    def _send_raw(self, hdr: QSPFrameHeader, payload: bytes) -> None:
        assert self.writer is not None
        data = encode_frame(hdr, payload)
        self.writer.write(data)
