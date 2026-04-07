import logging
from urllib.parse import urlencode

import httpx
from fastapi import Request, Response
from jose import jwt, JWTError

from .config import settings
from .redis import is_token_blacklisted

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


def _extract_user_from_token(request: Request) -> dict[str, str]:
    """Decode the JWT Bearer token and return user header dict.

    Returns empty dict when no token is present or token is invalid.
    The caller decides whether that's an error (based on route).
    """
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        return {}
    token = auth[7:]
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            return {}
        return {
            "x-user-id": str(user_id),
            "x-username": payload.get("username", ""),
            "x-avatar-url": payload.get("avatar_url", ""),
            "x-user-role": payload.get("role", ""),
        }
    except JWTError:
        return {}


async def proxy_request(
    request: Request, target_base_url: str, path: str,
    *, skip_auth: bool = False,
) -> Response:
    """Forward an HTTP request to the target microservice.

    When skip_auth=False (default), the gateway decodes the JWT and injects
    X-User-Id / X-Username / X-Avatar-Url / X-User-Role headers. The
    Authorization header is stripped so downstream services never see the raw
    token.

    When skip_auth=True (auth service), the request is passed through as-is.
    """

    url = f"{target_base_url}/{path.lstrip('/')}"

    if request.query_params:
        url = f"{url}?{urlencode(dict(request.query_params))}"

    # Build a stripped set of downstream headers that never leak hop-by-hop
    # and (unless we're skipping auth) never leak the raw Authorization token.
    skip_headers = _HOP_BY_HOP if skip_auth else _HOP_BY_HOP | {"authorization"}

    headers = {
        k: v
        for k, v in request.headers.items()
        if k.lower() not in skip_headers
    }

    # Inject gateway-verified user identity headers (non-auth routes only)
    if not skip_auth:
        user_headers = _extract_user_from_token(request)
        has_auth = request.headers.get("authorization", "").lower().startswith("bearer ")
        if has_auth and not user_headers:
            # Token was provided but is invalid/expired — fail fast
            return Response(
                content='{"detail":"Invalid or expired token"}',
                status_code=401,
                media_type="application/json",
            )
        # Check if the access token has been blacklisted (logged-out)
        if has_auth and user_headers:
            token = request.headers["authorization"][7:]
            if await is_token_blacklisted(token):
                return Response(
                    content='{"detail":"Token has been revoked"}',
                    status_code=401,
                    media_type="application/json",
                )
        headers.update(user_headers)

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
