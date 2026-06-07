import asyncio
import logging
import struct

from .const import CAMERA_PORTS, TCP_TIMEOUT

_LOGGER = logging.getLogger(__name__)

MAGIC = bytes.fromhex("ccddeeff")


def build_packet(token: bytes, pan: int, tilt: int, zoom: int) -> bytes:
    pkt = bytearray(72)
    pkt[0:4] = MAGIC
    struct.pack_into("<I", pkt, 4, 0x00004F77)
    struct.pack_into("<I", pkt, 8, 1)
    struct.pack_into("<I", pkt, 12, 72)
    pkt[20:28] = token
    struct.pack_into("<I", pkt, 28, 1)
    struct.pack_into("<i", pkt, 40, pan)
    struct.pack_into("<i", pkt, 44, tilt)
    struct.pack_into("<i", pkt, 48, zoom)
    return bytes(pkt)


async def _send_packet(host: str, pkt: bytes) -> None:
    for port in CAMERA_PORTS:
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port),
                timeout=TCP_TIMEOUT,
            )
            writer.write(pkt)
            await writer.drain()
            writer.close()
            await writer.wait_closed()
            return
        except (OSError, asyncio.TimeoutError) as exc:
            _LOGGER.debug("Port %d failed for %s: %s", port, host, exc)
    raise RuntimeError(f"Cannot reach {host} on ports {CAMERA_PORTS}")


async def send_ptz(host: str, token: bytes, pan: int, tilt: int, zoom: int) -> None:
    await _send_packet(host, build_packet(token, pan, tilt, zoom))
