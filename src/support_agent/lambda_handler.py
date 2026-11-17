"""AWS Lambda handler wrapping the FastAPI app via Mangum-compatible adapter.

We avoid adding Mangum as a hard dependency by using a thin ASGI bridge for
API Gateway HTTP API (payload 2.0) events.
"""

from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import urlencode

from support_agent.main import app


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Handle API Gateway HTTP API (v2) or REST proxy events."""
    return asyncio.run(_handle_async(event))


async def _handle_async(event: dict[str, Any]) -> dict[str, Any]:
    # Prefer HTTP API v2 shape.
    if "requestContext" in event and event["requestContext"].get("http"):
        http = event["requestContext"]["http"]
        method = http.get("method", "GET")
        path = event.get("rawPath") or http.get("path") or "/"
        query = event.get("rawQueryString") or ""
    else:
        method = event.get("httpMethod", "GET")
        path = event.get("path", "/")
        qs = event.get("queryStringParameters") or {}
        query = urlencode(qs)

    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    body = event.get("body") or ""
    if event.get("isBase64Encoded"):
        import base64

        body = base64.b64decode(body).decode("utf-8")

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "https",
        "path": path,
        "raw_path": path.encode(),
        "query_string": query.encode(),
        "headers": [(k.encode(), str(v).encode()) for k, v in headers.items()],
        "client": ("0.0.0.0", 0),
        "server": ("lambda", 443),
        "root_path": "",
    }

    status = 500
    response_headers: list[tuple[bytes, bytes]] = []
    chunks: list[bytes] = []

    async def receive() -> dict[str, Any]:
        return {
            "type": "http.request",
            "body": body.encode() if isinstance(body, str) else body,
            "more_body": False,
        }

    async def send(message: dict[str, Any]) -> None:
        nonlocal status, response_headers
        if message["type"] == "http.response.start":
            status = message["status"]
            response_headers = message.get("headers") or []
        elif message["type"] == "http.response.body":
            chunks.append(message.get("body") or b"")

    await app(scope, receive, send)  # type: ignore[arg-type]
    raw = b"".join(chunks)
    out_headers = {k.decode(): v.decode() for k, v in response_headers}
    return {
        "statusCode": status,
        "headers": out_headers,
        "body": raw.decode("utf-8", errors="replace"),
    }
