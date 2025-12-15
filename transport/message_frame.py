# MIT License © 2025 Motohiro Suzuki
from __future__ import annotations

import asyncio
import enum
import struct
from dataclasses import dataclass

MAGIC = b"QSP1"
VERSION = 1

# Header layout (network / big-endian):
# magic(4) version(1) type(1) stream_id(4) seq(8) epoch(4) flags(1) length(4)
_HDR = struct.Struct("!4sBBIQIBI")


class FrameType(enum.IntEnum):
    HELLO = 1
    HELLO_ACK = 2
    TEXT = 3
    REKEY = 4
    REKEY_ACK = 5
    ERROR = 6
    CLOSE = 7


# Backward-compatible aliases
QSPFrameType = FrameType


@dataclass(frozen=True)
class QSPFrameHeader:
    frame_type: FrameType
    stream_id: int
    seq: int
    epoch: int
    flags: int
    length: int

    def __post_init__(self) -> None:
        if not (0 <= int(self.frame_type) <= 255):
            raise ValueError("frame_type out of range")
        if not (0 <= self.stream_id <= 0xFFFFFFFF):
            raise ValueError("stream_id out of range")
        if not (0 <= self.seq <= 0xFFFFFFFFFFFFFFFF):
            raise ValueError("seq out of range")
        if not (0 <= self.epoch <= 0xFFFFFFFF):
            raise ValueError("epoch out of range")
        if not isinstance(self.flags, int):
            raise TypeError("flags must be int")
        if not (0 <= self.flags <= 255):
            raise ValueError("flags out of range")
        if not (0 <= self.length <= 0xFFFFFFFF):
            raise ValueError("length out of range")


# More backward-compatible aliases sometimes used in older stages
FrameHeader = QSPFrameHeader


def encode_frame(hdr: QSPFrameHeader, payload: bytes) -> bytes:
    if not isinstance(payload, (bytes, bytearray)):
        raise TypeError("payload must be bytes")
    if len(payload) != hdr.length:
        raise ValueError("payload length mismatch")
    head = _HDR.pack(
        MAGIC,
        VERSION,
        int(hdr.frame_type),
        hdr.stream_id,
        hdr.seq,
        hdr.epoch,
        hdr.flags,
        hdr.length,
    )
    return head + payload


def decode_frame(buf: bytes) -> tuple[QSPFrameHeader, bytes]:
    if len(buf) < _HDR.size:
        raise ValueError("buffer too short")
    magic, ver, ftype, stream_id, seq, epoch, flags, length = _HDR.unpack_from(buf, 0)
    if magic != MAGIC:
        raise ValueError("bad magic")
    if ver != VERSION:
        raise ValueError("bad version")
    payload = buf[_HDR.size : _HDR.size + length]
    if len(payload) != length:
        raise ValueError("payload truncated")
    hdr = QSPFrameHeader(
        frame_type=FrameType(ftype),
        stream_id=stream_id,
        seq=seq,
        epoch=epoch,
        flags=flags,
        length=length,
    )
    return hdr, payload


async def read_exactly(reader: asyncio.StreamReader, n: int) -> bytes:
    data = await reader.readexactly(n)
    return data


async def read_exact_frame_from_stream(reader: asyncio.StreamReader) -> tuple[QSPFrameHeader, bytes]:
    head = await read_exactly(reader, _HDR.size)
    magic, ver, ftype, stream_id, seq, epoch, flags, length = _HDR.unpack(head)
    if magic != MAGIC:
        raise ValueError("bad magic")
    if ver != VERSION:
        raise ValueError("bad version")
    payload = await read_exactly(reader, length)
    hdr = QSPFrameHeader(
        frame_type=FrameType(ftype),
        stream_id=stream_id,
        seq=seq,
        epoch=epoch,
        flags=flags,
        length=length,
    )
    return hdr, payload
