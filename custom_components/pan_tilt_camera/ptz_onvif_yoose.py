import asyncio
import hashlib
import logging
import uuid
from datetime import datetime, timezone

_LOGGER = logging.getLogger(__name__)

ONVIF_PORT = 5000
ONVIF_PATH = "/onvif/ptz_service"
HTTP_TIMEOUT = 3.0


def _wsse_header(username: str, password: str) -> str:
    nonce_raw = uuid.uuid4().bytes
    nonce_b64 = __import__("base64").b64encode(nonce_raw).decode()
    created = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    digest = __import__("base64").b64encode(
        hashlib.sha1(nonce_raw + created.encode() + password.encode()).digest()
    ).decode()
    return (
        '<wsse:Security xmlns:wsse="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd">'
        "<wsse:UsernameToken>"
        f"<wsse:Username>{username}</wsse:Username>"
        f'<wsse:Password Type="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-username-token-profile-1.0#PasswordDigest">{digest}</wsse:Password>'
        f"<wsse:Nonce>{nonce_b64}</wsse:Nonce>"
        f'<wsu:Created xmlns:wsu="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd">{created}</wsu:Created>'
        "</wsse:UsernameToken>"
        "</wsse:Security>"
    )


def _continuous_move_envelope(
    username: str, password: str, profile: str, pan: float, tilt: float, zoom: float
) -> bytes:
    wsse = _wsse_header(username, password)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope"
  xmlns:tptz="http://www.onvif.org/ver20/ptz/wsdl"
  xmlns:tt="http://www.onvif.org/ver10/schema">
<s:Header>{wsse}</s:Header>
<s:Body>
  <tptz:ContinuousMove>
    <tptz:ProfileToken>{profile}</tptz:ProfileToken>
    <tptz:Velocity>
      <tt:PanTilt x="{pan:.4f}" y="{tilt:.4f}"/>
      <tt:Zoom x="{zoom:.4f}"/>
    </tptz:Velocity>
  </tptz:ContinuousMove>
</s:Body>
</s:Envelope>""".encode()


async def _http_post(host: str, body: bytes) -> None:
    header = (
        f"POST {ONVIF_PATH} HTTP/1.1\r\n"
        f"Host: {host}:{ONVIF_PORT}\r\n"
        "Content-Type: application/soap+xml; charset=utf-8\r\n"
        "Connection: close\r\n"
        f"Content-Length: {len(body)}\r\n"
        "\r\n"
    ).encode() + body

    reader, writer = await asyncio.wait_for(
        asyncio.open_connection(host, ONVIF_PORT),
        timeout=HTTP_TIMEOUT,
    )
    try:
        writer.write(header)
        await writer.drain()
        response = await asyncio.wait_for(reader.read(4096), timeout=HTTP_TIMEOUT)
        _LOGGER.debug("ONVIF response: %s", response[:200])
        if b"200" not in response[:20]:
            _LOGGER.warning("ONVIF unexpected response: %s", response[:200])
    finally:
        writer.close()
        await writer.wait_closed()


async def send_ptz(
    host: str,
    username: str,
    password: str,
    profile: str,
    pan: float,
    tilt: float,
    zoom: float,
) -> None:
    body = _continuous_move_envelope(username, password, profile, pan, tilt, zoom)
    try:
        await _http_post(host, body)
    except (OSError, asyncio.TimeoutError) as exc:
        raise RuntimeError(f"ONVIF PTZ failed for {host}:{ONVIF_PORT}: {exc}") from exc
