# MIT License © 2025 Motohiro Suzuki
from __future__ import annotations

import asyncio
import os
import random
import logging

from diagnostics.logging_config import setup_logging

setup_logging()
log = logging.getLogger("qsp.fuzz")

async def send_random_garbage(host: str, port: int, rounds: int = 60, stage_tag: str = "ST135") -> None:
    # Connect and send malformed data in several modes.
    modes = ["random_bytes", "short_header", "bad_len", "bad_magic"]
    for i in range(rounds):
        mode = random.choice(modes)
        try:
            reader, writer = await asyncio.open_connection(host, port)
            if mode == "random_bytes":
                payload = os.urandom(random.randint(1, 2048))
            elif mode == "short_header":
                payload = b"\x00\x01\x02"
            elif mode == "bad_len":
                # looks like magic but declares huge len then closes
                payload = b"QSP1" + bytes([1, 1, 0, 0]) + (99999999).to_bytes(4, "big") + b"\x00" * 8
            else:  # bad_magic
                payload = b"NOPE" + os.urandom(32)

            writer.write(payload)
            await writer.drain()
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass

            log.info(f"[{stage_tag}][FUZZ][INFO] ROUND {i+1:02d} mode={mode}")
        except Exception as e:
            log.info(f"[{stage_tag}][FUZZ][INFO] ROUND {i+1:02d} mode={mode} exception={e}")

    log.info(f"[{stage_tag}][FUZZ][SUMMARY] total_rounds={rounds}")
