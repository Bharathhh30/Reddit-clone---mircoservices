import asyncio
import logging
from contextlib import asynccontextmanager

import httpx
import websockets
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .proxy import close_client, proxy_request

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("gateway")

# ---------------------------------------------------------------------------
# Route table: (gateway_prefix, target_base_url)
# ---------------------------------------------------------------------------
ROUTE_TABLE = [
    ("/auth", settings.AUTH_SERVICE_URL),
    ("/users", settings.USER_SERVICE_URL),
    ("/communities", settings.COMMUNITY_SERVICE_URL),
    ("/posts", settings.CONTENT_SERVICE_URL),
    ("/comments", settings.CONTENT_SERVICE_URL),
    ("/votes", settings.CONTENT_SERVICE_URL),
    ("/feed", settings.CONTENT_SERVICE_URL),
    ("/search", settings.PLATFORM_SERVICE_URL),
    ("/notifications", settings.PLATFORM_SERVICE_URL),
    ("/dashboard", settings.PLATFORM_SERVICE_URL),
]

# WebSocket paths → target base URL
WS_ROUTE_TABLE = [
    ("/ws/feed", settings.PLATFORM_SERVICE_URL),
    ("/ws/community/", settings.PLATFORM_SERVICE_URL),
    ("/ws/post/", settings.PLATFORM_SERVICE_URL),
    ("/ws/notifications", settings.PLATFORM_SERVICE_URL),
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Gateway starting on port %s", settings.GATEWAY_PORT)
    yield
    await close_client()
    logger.info("Gateway shut down")


app = FastAPI(title="Reddit-Clone API Gateway", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------
@app.get("/health")
async def health():
    return {"status": "ok", "service": "gateway"}


# ---------------------------------------------------------------------------
# HTTP reverse proxy  –  /api/v1/{service_prefix}/{path}
# ---------------------------------------------------------------------------
@app.api_route(
    "/api/v1/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
)
async def http_proxy(request: Request, path: str):
    """
    Match /api/v1/<prefix>/... against ROUTE_TABLE and forward.
    Example: GET /api/v1/auth/login  →  http://localhost:8001/v1/auth/login
    """
    for prefix, target_url in ROUTE_TABLE:
        stripped = prefix.lstrip("/")
        if path == stripped or path.startswith(f"{stripped}/"):
            upstream_path = f"/v1/{path}"
            # Auth service keeps its own JWT handling (it issues tokens)
            is_auth = stripped == "auth"
            return await proxy_request(request, target_url, upstream_path, skip_auth=is_auth)

    return {"detail": "No upstream service for this path"}, 404


# ---------------------------------------------------------------------------
# WebSocket reverse proxy  –  /ws/{path}
# ---------------------------------------------------------------------------
@app.websocket("/ws/{path:path}")
async def ws_proxy(client_ws: WebSocket, path: str):
    """
    Proxy WebSocket connections to the Platform service.
    /ws/feed, /ws/community/{id}, /ws/post/{id}, /ws/notifications?token=...
    """
    full_path = f"/ws/{path}"

    # Build target URL
    target_http = settings.PLATFORM_SERVICE_URL  # e.g. http://localhost:8005
    target_ws = target_http.replace("http://", "ws://").replace(
        "https://", "wss://"
    )
    target_url = f"{target_ws}{full_path}"

    # Forward query params (needed for ?token=...)
    if client_ws.scope.get("query_string"):
        qs = client_ws.scope["query_string"].decode()
        if qs:
            target_url = f"{target_url}?{qs}"

    await client_ws.accept()

    try:
        async with websockets.connect(target_url, ping_interval=None) as upstream_ws:
            done = asyncio.Event()

            async def client_to_upstream():
                try:
                    while True:
                        data = await client_ws.receive_text()
                        await upstream_ws.send(data)
                except (WebSocketDisconnect, Exception):
                    done.set()

            async def upstream_to_client():
                try:
                    async for msg in upstream_ws:
                        await client_ws.send_text(
                            msg if isinstance(msg, str) else msg.decode()
                        )
                except (websockets.exceptions.ConnectionClosed, Exception):
                    pass
                finally:
                    done.set()

            task_c2u = asyncio.create_task(client_to_upstream())
            task_u2c = asyncio.create_task(upstream_to_client())

            await done.wait()

            task_c2u.cancel()
            task_u2c.cancel()

            try:
                await upstream_ws.close()
            except Exception:
                pass
    except Exception as e:
        logger.error("WS proxy error: %s", e)
    finally:
        try:
            await client_ws.close()
        except Exception:
            pass
