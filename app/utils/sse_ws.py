from __future__ import annotations

from typing import Dict
from fastapi import WebSocket
import websockets


async def websocket_proxy(client_ws: WebSocket, upstream_url: str, headers: Dict[str, str]):
    await client_ws.accept()
    try:
        async with websockets.connect(upstream_url, extra_headers=headers) as upstream:
            async def client_to_upstream():
                try:
                    while True:
                        msg = await client_ws.receive_text()
                        await upstream.send(msg)
                except Exception:
                    await upstream.close()

            async def upstream_to_client():
                try:
                    while True:
                        msg = await upstream.recv()
                        await client_ws.send_text(msg)
                except Exception:
                    await client_ws.close()

            import asyncio
            await asyncio.gather(client_to_upstream(), upstream_to_client())
    except Exception:
        await client_ws.close()

