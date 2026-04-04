import logging
from urllib.parse import urlencode

import httpx
from fastapi import Request, Response

logger = logging.getLogger("gateway")

_client: httpx.AsyncClient | None = None


async def get_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(timeout=30.0, follow_redirects=True)
    return _client


async def close_client():
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


_HOP_BY_HOP = frozenset(
    {
        "connection",
        "keep-alive",
        "proxy-authenticate",
        "proxy-authorization",
        "te",
        "trailers",
        "transfer-encoding",
        "upgrade",
        "host",
        "content-length",
        "content-encoding",
    }
)


async def proxy_request(
    request: Request, target_base_url: str, path: str
) -> Response:
    """Forward an HTTP request to the target microservice."""

    url = f"{target_base_url}/{path.lstrip('/')}"

    if request.query_params:
        url = f"{url}?{urlencode(dict(request.query_params))}"

    headers = {
        k: v
        for k, v in request.headers.items()
        if k.lower() not in _HOP_BY_HOP
    }

    body = await request.body()

    client = await get_client()

    logger.info("%s %s -> %s", request.method, request.url.path, url)

    upstream = await client.request(
        method=request.method,
        url=url,
        headers=headers,
        content=body,
    )

    response_headers = {
        k: v
        for k, v in upstream.headers.items()
        if k.lower() not in _HOP_BY_HOP
    }

    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        headers=response_headers,
    )
