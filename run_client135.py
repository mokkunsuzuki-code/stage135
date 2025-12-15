# MIT License © 2025 Motohiro Suzuki
import asyncio
from api.qsp_client_async import QSPClientAsync

async def main() -> None:
    c = QSPClientAsync(host="127.0.0.1", port=9033)
    await c.connect()

    # epoch=1 send
    for i in range(10):
        await c.send_text(f"Hello Stage135 msg#{i}", stream_id=1)
        await asyncio.sleep(0.05)

    # Rekey to epoch=2
    await c.rekey()

    # epoch=2 send
    for i in range(5):
        await c.send_text(f"After REKEY msg#{i}", stream_id=1)
        await asyncio.sleep(0.05)

    await c.close()

if __name__ == "__main__":
    asyncio.run(main())
