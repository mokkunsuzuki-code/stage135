# MIT License © 2025 Motohiro Suzuki
from __future__ import annotations

import asyncio
import json
import uuid
from typing import Optional

from transport.message_frame import (
    FrameType,
    QSPFrameHeader,
    encode_frame,
    read_exact_frame_from_stream,
)

from qsp_core.key_switch import choose_key_material  # stage135の設計に合わせて存在する想定


class QSPServerAsync:
    def __init__(self, host: str = "127.0.0.1", port: int = 9033) -> None:
        self.host = host
        self.port = port

    async def start(self) -> None:
        server = await asyncio.start_server(self._handle_client, self.host, self.port)
        print(f"[ST135][SERVER][INFO] Server started on ({self.host}:{self.port})")
        async with server:
            await server.serve_forever()

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        peer = writer.get_extra_info("peername")
        print(f"[ST135][SERVER][INFO] Client connected from {peer}")

        session_id = str(uuid.uuid4())
        epoch = 1
        sig_mode = "HMAC_DEMO"

        try:
            # first must be HELLO
            h, p = await read_exact_frame_from_stream(reader)
            if h.frame_type != FrameType.HELLO:
                await self._send_error(writer, epoch, "expected_hello")
                writer.close()
                await writer.wait_closed()
                return

            hello = json.loads(p.decode("utf-8"))
            sig_mode = str(hello.get("sig_mode", "HMAC_DEMO"))

            # HELLO_ACK
            ack_obj = {"t": "hello_ack", "session_id": session_id, "epoch": epoch, "sig_mode": sig_mode}
            ack_payload = json.dumps(ack_obj).encode("utf-8")
            ack_hdr = QSPFrameHeader(
                frame_type=FrameType.HELLO_ACK,
                stream_id=0,
                seq=0,
                epoch=0,
                flags=0,
                length=len(ack_payload),
            )
            writer.write(encode_frame(ack_hdr, ack_payload))
            await writer.drain()

            print(f"[ST135][SERVER][INFO] Handshake OK session_id={session_id} sig_mode={sig_mode}")

            # main loop
            while True:
                rh, rp = await read_exact_frame_from_stream(reader)

                if rh.frame_type == FrameType.TEXT:
                    _ = choose_key_material(epoch=rh.epoch)
                    text = rp.decode("utf-8", errors="replace")
                    print(f"[ST135][SERVER][INFO] TEXT sid={rh.stream_id} seq={rh.seq} epoch={rh.epoch} text={text}")

                elif rh.frame_type == FrameType.REKEY:
                    epoch = max(epoch + 1, rh.epoch + 1)
                    ack = json.dumps({"t": "rekey_ack", "epoch": epoch}).encode("utf-8")
                    ah = QSPFrameHeader(
                        frame_type=FrameType.REKEY_ACK,
                        stream_id=0,
                        seq=rh.seq,
                        epoch=epoch,
                        flags=0,
                        length=len(ack),
                    )
                    writer.write(encode_frame(ah, ack))
                    await writer.drain()
                    print(f"[ST135][SERVER][INFO] REKEY applied epoch={epoch}")

                elif rh.frame_type == FrameType.CLOSE:
                    print("[ST135][SERVER][INFO] CLOSE received")
                    break

                else:
                    await self._send_error(writer, epoch, f"unexpected_frame:{int(rh.frame_type)}")

        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        except Exception as e:
            print(f"[ST135][SERVER][ERROR] Exception: {e}")
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            print(f"[ST135][SERVER][INFO] Session closed: {peer}")

    async def _send_error(self, writer: asyncio.StreamWriter, epoch: int, reason: str) -> None:
        payload = json.dumps({"t": "error", "reason": reason}).encode("utf-8")
        hdr = QSPFrameHeader(
            frame_type=FrameType.ERROR,
            stream_id=0,
            seq=0,
            epoch=epoch,
            flags=0,
            length=len(payload),
        )
        writer.write(encode_frame(hdr, payload))
        await writer.drain()
