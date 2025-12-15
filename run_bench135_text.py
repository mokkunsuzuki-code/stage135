# MIT License © 2025 Motohiro Suzuki
import asyncio
import time
from api.qsp_client_async import QSPClientAsync

async def main(rounds: int = 200) -> None:
    c = QSPClientAsync(host="127.0.0.1", port=9033)
    await c.connect()

    start = time.perf_counter()
    for i in range(rounds):
        await c.send_text(f"[Stage135 BENCH] round={i}", stream_id=1)
    total = time.perf_counter() - start

    await c.close()

    rps = rounds / total if total > 0 else 0.0
    print(f"[ST135][BENCH] rounds={rounds} total_sec={total:.4f} rps={rps:.2f}")

if __name__ == "__main__":
    asyncio.run(main())
