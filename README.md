# Reddit Clone

A full-featured Reddit-style platform built with a **microservices architecture**. Six backend services communicate via **RabbitMQ**, fronted by an **API Gateway**, with a **React** SPA and real-time **WebSocket** updates.

> The original **monolith** (SQLite + single FastAPI app) lives in [`/src/`](src/) — see its [own README](src/README.md).

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React 19, TypeScript, Vite 8, Tailwind CSS 4, shadcn/ui, Zustand, React Router 7, React Hook Form + Zod |
| **API Gateway** | FastAPI, httpx (reverse proxy), WebSocket forwarding, Redis (token blacklist) |
| **Services** | FastAPI, async SQLAlchemy 2.0, Pydantic v2 |
| **Database** | PostgreSQL 16 (one DB per service) |
| **Migrations** | Alembic (per service, async via asyncpg) |
| **Auth** | JWT HS256 (python-jose) + bcrypt (passlib) |
| **Cache / Blacklist** | Redis |
| **Messaging** | RabbitMQ (aio-pika, topic exchange) |
| **Real-time** | WebSockets (FastAPI native) |
| **Email** | aiosmtplib + Gmail App Password (STARTTLS) |
| **Background Jobs** | APScheduler (AsyncIOScheduler) |
| **Containerization** | Docker Compose |
| **Package Manager** | uv |
| **Testing** | pytest, pytest-asyncio, pytest-cov (544 tests, 80%+ coverage) |

---

## Architecture Overview

```
┌────────────────────────────────────────────────────────────┐
│                       React SPA                            │
│           (Vite + Tailwind + shadcn/ui + Zustand)          │
└─────────────────────────┬──────────────────────────────────┘
                          │  HTTP / WebSocket
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                   API Gateway  :8000                         │
│  JWT validation · Token blacklist · Header injection        │
│  Reverse proxy (httpx) · WebSocket forwarding               │
└──┬──────────┬──────────┬──────────┬──────────┬──────────────┘
   │          │          │          │          │
   ▼          ▼          ▼          ▼          ▼
┌──────┐  ┌──────┐  ┌─────────┐  ┌───────┐  ┌────────┐
│ Auth │  │ User │  │Community│  │Content│  │Platform│
│ :8001│  │ :8002│  │  :8003  │  │ :8004 │  │  :8005 │
└──┬───┘  └──┬───┘  └──┬──────┘  └──┬────┘  └──┬─────┘
   │         │         │            │           │
   ▼         ▼         ▼            ▼           ▼
 auth_db   user_db  community_db content_db  platform_db
             (PostgreSQL 16 — one database per service)

         ┌──────────────┐       ┌───────┐
         │   RabbitMQ   │       │ Redis │
         │  (pub/sub)   │       │(cache)│
         └──────────────┘       └───────┘
```

### Service Responsibilities

| Service | Port | Role |
|---------|------|------|
| **Gateway** | 8000 | Reverse proxy, JWT validation, token blacklist (Redis), header injection (`X-User-Id`, `X-Username`, `X-Avatar-Url`, `X-User-Role`), WebSocket forwarding |
| **Auth** | 8001 | Registration, login, logout, JWT issuance, email verification, password reset, refresh token rotation, rate limiting |
| **User** | 8002 | User profiles, preferences, karma tracking |
| **Community** | 8003 | Community CRUD, memberships, roles, banning, health scoring, join requests (private communities) |
| **Content** | 8004 | Posts (text/link/media), comments (threaded + @mentions), votes (atomic SQL scoring), tags, feed generation |
| **Platform** | 8005 | Search (6 tabs), notifications (with debounce), dashboards (admin/mod/member), WebSocket connection management |

### Layered Architecture (per service)

Each service follows the same strict layered pattern:

```
Router (v1/)  →  Service  →  Repository  →  SQLAlchemy Models
  (HTTP)       (business)    (DB queries)       (ORM)
```

- **Schemas** (Pydantic v2) sit alongside for request/response validation
- **Core** contains config, dependencies, enums, security, Redis, and RabbitMQ helpers

---

## Event-Driven Communication (RabbitMQ)

Services communicate asynchronously through a `reddit_clone_events` topic exchange using a **choreography saga** pattern — no central orchestrator.

| Event | Published by | Consumed by | Effect |
|-------|-------------|-------------|--------|
| `user.created` | Auth | User (create profile), Platform (search index) |
| `user.updated` | User | Community, Content, Platform (sync profile) |
| `post.created` | Content | Community (post count), Platform (search + WS broadcast) |
| `post.updated` | Content | Platform (update search index) |
| `post.deleted` | Content | Community (decrement post count) |
| `comment.created` | Content | Platform (notifications + WS broadcast) |
| `comment.deleted` | Content | Platform (cleanup) |
| `vote.cast` | Content | Platform (karma + notifications + WS broadcast) |
| `community.created` | Community | Platform (search index) |
| `community.updated` | Community | Platform (search index) |
| `member.joined` | Community | Platform (stats + notifications) |
| `member.left` | Community | Platform (stats) |
| `member.removed` | Community | Platform (notifications) |
| `member.banned/unbanned` | Community | Platform (notifications) |
| `join_requested/approved/rejected` | Community | Platform (notifications) |
| `role_updated` | Community | Platform (notifications) |

All queues are **durable** with **persistent delivery** — messages survive service restarts. Each consumer is **idempotent** (Platform uses Redis `event_id` deduplication).

---

## API Gateway

Built entirely in **FastAPI** — no external tools (no Kong, no Nginx).

```
Frontend → Gateway :8000 → Downstream Service
```

**Request flow:**
1. Decode JWT from `Authorization: Bearer <token>` header
2. Check token blacklist in Redis
3. Extract `sub`, `username`, `avatar_url`, `role` from JWT payload
4. Strip `Authorization` header
5. Inject `X-User-Id`, `X-Username`, `X-Avatar-Url`, `X-User-Role` headers
6. Proxy to the correct downstream service via `httpx.AsyncClient`

**Route table:**
```
/api/v1/auth/*          → auth:8001       (skip_auth — JWT passed through)
/api/v1/users/*         → user:8002
/api/v1/communities/*   → community:8003
/api/v1/posts/*         → content:8004
/api/v1/comments/*      → content:8004
/api/v1/votes/*         → content:8004
/api/v1/feed/*          → content:8004
/api/v1/search/*        → platform:8005
/api/v1/notifications/* → platform:8005
/api/v1/dashboard/*     → platform:8005

/ws/feed                → platform:8005   (WebSocket)
/ws/community/{id}      → platform:8005   (WebSocket)
/ws/post/{id}           → platform:8005   (WebSocket)
/ws/notifications       → platform:8005   (WebSocket)
```

**Exceptions:**
- **Auth routes** — `skip_auth=True`, JWT passed through (Auth Service needs the raw token)
- **WebSocket** — Platform Service validates token from `?token=` query param (WS can't send custom headers)

**Security:** Downstream services trust `X-User-*` headers blindly — safe because they are only reachable via the internal Docker network.

---

## Real-time WebSockets

WebSocket connections are established through the Gateway and managed by Platform's `ConnectionManager`:

| URL | Room | Events |
|-----|------|--------|
| `/ws/feed?token=` | Global feed | `new_post`, `vote_update` |
| `/ws/community/{id}?token=` | Community | `new_post`, `vote_update` |
| `/ws/post/{id}?token=` | Post | `new_comment`, `comment_updated`, `comment_deleted`, `vote_update` |
| `/ws/notifications?token=` | User-private | `notification` |

---

## Frontend

### Tech Stack

React 19 + TypeScript + Vite 8 + Tailwind CSS 4 + shadcn/ui + Zustand + React Router 7

### Pages & Routes

| Route | Page |
|-------|------|
| `/` | Feed (hot/new/top, all/joined, infinite scroll) |
| `/login` | Login |
| `/register` | Register |
| `/forgot-password` | Forgot password |
| `/reset-password` | Reset password |
| `/submit` | Create post (text/link/media) |
| `/post/:id` | Post detail + threaded comments |
| `/r/:slug` | Community page + posts |
| `/u/:username` | User profile |
| `/search` | Search (posts, communities, comments, media, people) |
| `/create-community` | Create community |
| `/notifications` | Notification list |
| `/dashboard` | Admin / moderator / user dashboard |
| `/settings` | User settings |
| `/tag/:tagName` | Posts by tag |

### State Management (Zustand)

| Store | Purpose |
|-------|---------|
| `authStore` | Auth state, tokens, login/logout, auto-refresh |
| `feedStore` | Feed posts, sorting, filtering, infinite scroll |
| `communityStore` | Joined communities, current community |
| `postDetailStore` | Current post, comments tree |
| `notificationStore` | Notifications, unread count, live updates |
| `uiStore` | Theme (dark/light), toasts |

### Key Frontend Features

- Dark/light theme toggle
- Infinite scroll on feeds (IntersectionObserver, 20 posts per page)
- Debounced search (300ms)
- Real-time notifications via WebSocket
- @mention support in comments
- Threaded comment display (4 levels deep)
- Voting with instant optimistic UI feedback
- Private community lock icon for non-members
- Axios interceptor with auto-refresh on 401

---

## API Endpoints Reference

All endpoints are accessed through the Gateway at `:8000/api/v1/`.

### Auth — `/auth`
| Method | Path | Description |
|--------|------|-------------|
| POST | `/auth/register` | Register a new user |
| POST | `/auth/login` | Login — returns access + refresh tokens |
| POST | `/auth/logout` | Blacklist access token + revoke refresh token |
| POST | `/auth/refresh` | Get new access token from refresh token |
| GET | `/auth/verify-email?token=` | Verify email |
| POST | `/auth/forgot-password` | Send password reset email |
| GET | `/auth/reset-password?token=` | Validate reset token |
| POST | `/auth/reset-password` | Reset password with token |

### Users — `/users`
| Method | Path | Description |
|--------|------|-------------|
| GET | `/users/me` | Get own profile |
| PUT | `/users/me` | Update own profile |
| GET | `/users/{username}` | Get public profile |

### Communities — `/communities`
| Method | Path | Description |
|--------|------|-------------|
| POST | `/communities/` | Create community |
| GET | `/communities/` | List communities |
| GET | `/communities/my-memberships` | Joined communities |
| GET | `/communities/{slug}` | Get community by slug |
| GET | `/communities/by-id/{id}` | Get by ID (internal) |
| PUT | `/communities/{id}` | Update community (owner) |
| DELETE | `/communities/{id}` | Delete community (owner) |
| POST | `/communities/{id}/join` | Join / request to join (private) |
| POST | `/communities/{id}/leave` | Leave community |
| GET | `/communities/{id}/members` | List members |
| PUT | `/communities/{id}/role` | Update member role (mod) |
| POST | `/communities/{id}/remove-member` | Remove member (mod) |
| POST | `/communities/{id}/ban` | Ban member (mod) |
| POST | `/communities/{id}/unban` | Unban member (mod) |
| GET | `/communities/{id}/ban-status` | Check ban status |
| GET | `/communities/{id}/banned` | List banned members |
| GET | `/communities/{id}/pending` | Pending join requests |
| POST | `/communities/{id}/approve/{req_id}` | Approve join request |
| POST | `/communities/{id}/reject/{req_id}` | Reject join request |

### Posts — `/posts`
| Method | Path | Description |
|--------|------|-------------|
| POST | `/posts/` | Create post (text/link/media) |
| GET | `/posts/{id}` | Get single post |
| PUT | `/posts/{id}` | Update post (author) |
| DELETE | `/posts/{id}` | Delete post (author) |
| GET | `/posts/community/{id}?sort=hot\|new\|top` | Community posts (paginated) |
| GET | `/posts/community/{id}/removed` | Removed posts (mod) |
| GET | `/posts/community/{id}/stats` | Community post stats |
| GET | `/posts/user/{id}` | User's posts |
| POST | `/posts/{id}/remove` | Moderator remove |
| POST | `/posts/{id}/restore` | Moderator restore |
| GET | `/posts/tag/{tag_name}` | Posts by tag |
| GET | `/posts/community/{id}/recent-tags` | Recent tags |

### Comments — `/comments`
| Method | Path | Description |
|--------|------|-------------|
| POST | `/comments/` | Create comment or reply (supports @mentions) |
| GET | `/comments/post/{post_id}` | Threaded comments for a post |
| GET | `/comments/user/{author_id}` | User's comments |
| PUT | `/comments/{id}` | Edit comment |
| DELETE | `/comments/{id}` | Soft-delete comment |

### Votes — `/votes`
| Method | Path | Description |
|--------|------|-------------|
| POST | `/votes/` | Cast / flip / undo vote on post or comment |

### Feed — `/feed`
| Method | Path | Description |
|--------|------|-------------|
| GET | `/feed/?sort=hot\|new\|top&filter=all\|joined` | Personalized feed (infinite scroll) |

### Search — `/search`
| Method | Path | Description |
|--------|------|-------------|
| GET | `/search/?q=&type=all\|posts\|communities\|comments\|media\|people` | Full-text search (6 tabs) |

### Notifications — `/notifications`
| Method | Path | Description |
|--------|------|-------------|
| GET | `/notifications/` | List notifications |
| GET | `/notifications/unread-count` | Unread count |
| PATCH | `/notifications/read-all` | Mark all as read |
| PATCH | `/notifications/{id}/read` | Mark one as read |

### Dashboard — `/dashboard`
| Method | Path | Auth |
|--------|------|------|
| GET | `/dashboard/admin` | Admin role |
| GET | `/dashboard/moderator/{community_id}` | Moderator / owner |
| GET | `/dashboard/me` | Any authenticated user |

---

## Community Health Score

Runs every 24 hours via APScheduler in the Community service:

```
health_score = (post_frequency   × 0.30)
             + (engagement        × 0.30)
             + (member_count      × 0.20)
             + (vote_positivity   × 0.10)
             + (member_growth     × 0.10)

Each signal = min(raw_value / max_reference, 1.0)
```

---

## Security

| Feature | Implementation |
|---------|---------------|
| Password hashing | bcrypt via passlib |
| Auth | JWT HS256 — 30-min access tokens, 30-day refresh tokens |
| Logout | Access token blacklisted in Redis; refresh token revoked in DB |
| Rate limiting | 5 login attempts per IP per 15 min (Redis) |
| SQL injection | SQLAlchemy parameterized queries |
| Private communities | Membership enforced at service layer + frontend lock icon |
| Role-based access | Site-level (`UserRole`: admin/member) + per-community (`CommunityRole`: creator/moderator/member) |
| Token blacklist | Redis-backed JWT revocation checked at Gateway |
| Header injection | Gateway strips `Authorization` header — downstream never sees raw JWT |
| Inter-service auth | Trusted headers on internal Docker network only |

---

## Project Structure

```
reddit-clone/
├── docker-compose.yml              # All infrastructure + all 6 services
├── setup.ps1                       # Windows setup script (infra + migrations + services)
├── Dockerfile                      # Monolith container (SQLite version)
├── pyproject.toml                  # Monolith dependencies
│
├── src/                            # Monolith (original — SQLite, single-process)
│   ├── main.py                     # FastAPI app, 10 routers, APScheduler lifespan
│   ├── database.py                 # Async SQLAlchemy + SQLite (aiosqlite)
│   ├── core/                       # Config, security, Redis, rate limiter, enums, WebSocket manager
│   ├── models/                     # 9 models (User, Post, Comment, Vote, Community, etc.)
│   ├── repositories/               # Data access layer (9 repos)
│   ├── services/                   # Business logic (12 services)
│   ├── schemas/                    # Pydantic DTOs (10 schema files)
│   ├── routers/                    # HTTP endpoints (10 routers)
│   └── jobs/                       # APScheduler background jobs (health score, token cleanup)
│
├── services/
│   ├── gateway/                    # API Gateway (port 8000)
│   │   └── src/
│   │       ├── main.py             # Route table + WebSocket proxy
│   │       ├── proxy.py            # HTTP/WS proxy with JWT validation + header injection
│   │       ├── config.py           # Service URLs
│   │       └── redis.py            # Token blacklist check
│   │
│   ├── auth/                       # Auth Service (port 8001)
│   │   ├── src/
│   │   │   ├── models/             # User, RefreshToken, EmailToken
│   │   │   ├── routers/v1/         # Auth endpoints
│   │   │   ├── services/           # Auth logic, email sending
│   │   │   ├── repositories/       # DB queries
│   │   │   ├── schemas/            # Pydantic DTOs
│   │   │   └── core/               # Config, security, redis, rate limiter, rabbitmq
│   │   ├── alembic/                # Migrations (asyncpg)
│   │   ├── tests/                  # 90 tests, 82% coverage
│   │   └── Dockerfile
│   │
│   ├── user/                       # User Service (port 8002)
│   │   ├── src/                    # UserProfile model, karma tracking
│   │   ├── tests/                  # 37 tests, 80% coverage
│   │   └── Dockerfile
│   │
│   ├── community/                  # Community Service (port 8003)
│   │   ├── src/
│   │   │   ├── models/             # Community, CommunityMember, CommunityBan
│   │   │   ├── services/           # Membership, health scoring
│   │   │   └── core/consumer.py    # RabbitMQ: post.created, user.updated
│   │   ├── tests/                  # 142 tests, 85% coverage
│   │   └── Dockerfile
│   │
│   ├── content/                    # Content Service (port 8004)
│   │   ├── src/
│   │   │   ├── models/             # Post, Comment, Vote, Tag
│   │   │   ├── services/           # Post, comment, vote logic
│   │   │   └── core/               # community_client (HTTP cross-service), rabbitmq publisher
│   │   ├── tests/                  # 152 tests, 80% coverage
│   │   └── Dockerfile
│   │
│   └── platform/                   # Platform Service (port 8005)
│       ├── src/
│       │   ├── models/             # Notification, *Search (4), *Stats (2)
│       │   ├── consumers/          # 15 RabbitMQ event handlers (7 consumer files)
│       │   ├── routers/            # Search, notifications, dashboard, websocket
│       │   └── core/               # ConnectionManager (4 WS room types), redis
│       ├── tests/                  # 123 tests, 84% coverage
│       └── Dockerfile
│
├── frontend/                       # React SPA
│   ├── src/
│   │   ├── app/                    # Router, layout, providers
│   │   ├── features/               # Feature modules (auth, feed, post, community, ...)
│   │   │   └── {feature}/
│   │   │       ├── components/     # Feature-specific UI components
│   │   │       ├── hooks/          # Feature-specific hooks
│   │   │       ├── schemas/        # Zod validation schemas
│   │   │       └── services/       # API call functions
│   │   ├── components/             # Shared components (Navbar, Sidebar, ThemeToggle, shadcn/ui)
│   │   ├── store/                  # Zustand stores (auth, feed, community, notifications, ui)
│   │   ├── hooks/                  # Global hooks (useWebSocket)
│   │   ├── lib/                    # Axios client, Cloudinary, utils
│   │   └── types/                  # TypeScript types
│   ├── package.json
│   └── vite.config.ts
│
└── docs/
    ├── ARCHITECTURE.md             # Detailed architecture reference
    ├── CONCEPTS.md                 # Technical concepts explained
    ├── SPRINT_PLAN.md              # Development phases & progress
    └── WHAT_WAS_DONE.md            # Running changelog
```

---

## Running Locally

### Prerequisites

- Docker & Docker Compose
- Node.js 20+
- Python 3.13+
- [uv](https://docs.astral.sh/uv/) package manager

### Quick Start (Docker Compose)

```bash
# Start everything — infrastructure + all 6 microservices
docker compose up -d

# Verify all containers are running
docker compose ps
```

This starts PostgreSQL, Redis, RabbitMQ, plus all 6 services (gateway, auth, user, community, content, platform). Database initialization is handled by `scripts/init-db.sh` mounted into the PostgreSQL container.

### Using the setup script (Windows — local dev)

```powershell
# Full setup: start infra, install deps, run migrations, start services
.\setup.ps1 -StartServices

# Setup only (infra + migrations, no services)
.\setup.ps1

# Stop services only
.\setup.ps1 -Stop

# Stop everything (services + Docker infra)
.\setup.ps1 -StopAll
```

### Frontend

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173
```

### Service URLs

| Service | URL |
|---------|-----|
| Gateway (API) | http://localhost:8000 |
| Frontend | http://localhost:5173 |
| RabbitMQ UI | http://localhost:15672 (guest/guest) |
| Auth Docs | http://localhost:8001/docs |
| User Docs | http://localhost:8002/docs |
| Community Docs | http://localhost:8003/docs |
| Content Docs | http://localhost:8004/docs |
| Platform Docs | http://localhost:8005/docs |

---

## Testing

Each service has its own test suite using `pytest` with `AsyncMock`/`MagicMock` (pure unit tests):

```bash
cd services/auth
uv run pytest tests/ --cov=src --cov-report=term-missing
```

| Service | Tests | Coverage | Test Files |
|---------|-------|----------|------------|
| Auth | 90 | 82% | 6 (repos, routers, schemas, services, utils, conftest) |
| User | 37 | 80% | 6 |
| Community | 142 | 85% | 7 (+consumer, +health) |
| Content | 152 | 80% | 6 |
| Platform | 123 | 84% | 7 (+consumers, +utils) |
| **Total** | **544** | **80%+** | **32** |

---

## Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| PostgreSQL per service | Independence — each service can migrate/scale independently |
| RabbitMQ topic exchange | Loose coupling — publishers don't know consumers |
| Choreography saga | No central orchestrator — each service reacts to events |
| JWT carries global role | Gateway decodes once, services read `X-User-Role` header |
| FastAPI API Gateway | Pure Python — no external dependencies (Kong, Nginx) |
| SQL atomic vote scoring | `vote_score = vote_score + delta` prevents race conditions |
| WS vote broadcasts include `voter_id` | Prevents double-counting on the voter's client |
| Platform as event sink | Owns search, notifications, dashboards — zero cross-service calls at query time |
| Redis event deduplication | `platform:processed:{event_id}` ensures idempotent consumers |