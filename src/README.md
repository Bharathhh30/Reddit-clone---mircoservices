# Reddit Clone — Monolith Version

The original single-process implementation of the Reddit clone. All features run in **one FastAPI application** backed by **SQLite** (via aiosqlite).

> This is the monolith. The decomposed **microservices** version lives in [`/services/`](../services/) — see the [main README](../README.md).

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Framework** | FastAPI |
| **ORM** | SQLAlchemy 2.0 (async) |
| **Database** | SQLite (aiosqlite) |
| **Migrations** | Alembic |
| **Auth** | JWT HS256 (python-jose) + bcrypt (passlib) |
| **Cache** | Redis (rate limiting, token blacklist) |
| **Email** | aiosmtplib |
| **Background Jobs** | APScheduler (AsyncIOScheduler) |
| **Real-time** | WebSockets (FastAPI native) |
| **Containerization** | Docker + Docker Compose |
| **Package Manager** | uv |

---

## Architecture

Follows a strict **layered architecture** pattern:

```
┌────────────────────────────────────────────────────┐
│                   FastAPI App                       │
│              src/main.py (10 routers)               │
├────────────────────────────────────────────────────┤
│                                                    │
│   Routers (HTTP)   →   Services (Business Logic)   │
│        ↓                       ↓                   │
│   Schemas (DTO)        Repositories (DB Access)    │
│                                ↓                   │
│                     SQLAlchemy Models (ORM)         │
│                                ↓                   │
│                          SQLite DB                  │
│                                                    │
├────────────────────────────────────────────────────┤
│   Core: config, security, redis, rate_limiter,     │
│         enums, dependencies, connection_manager     │
├────────────────────────────────────────────────────┤
│   Jobs: health_score, token_cleanup (APScheduler)  │
└────────────────────────────────────────────────────┘
```

---

## Folder Structure

```
src/
├── __init__.py
├── main.py                        # FastAPI app, mounts 10 routers, APScheduler lifespan
├── database.py                    # Async SQLAlchemy engine (SQLite), session factory, Base
│
├── core/
│   ├── config.py                  # pydantic-settings: DATABASE_URL, SECRET_KEY, SMTP, REDIS_URL
│   ├── security.py                # JWT encode/decode, password hashing (bcrypt)
│   ├── dependencies.py            # get_current_user, get_db, require_admin, require_moderator
│   ├── redis.py                   # Redis client, token blacklist, is_token_blacklisted
│   ├── rate_limiter.py            # Login rate limiting (5 attempts / 15 min per IP)
│   ├── connection_manager.py      # WebSocket connection manager (in-memory rooms)
│   ├── enums.py                   # UserRole (ADMIN/MEMBER), CommunityRole, VoteValue, PostType, etc.
│   ├── utils.py                   # Miscellaneous utilities
│   └── check_tables.py            # DB table inspection helper
│
├── models/                        # SQLAlchemy ORM models (9)
│   ├── user.py                    # User (UUID PK, username, email, hashed_password, role, karma)
│   ├── post.py                    # Post (title, body, post_type, vote_score, is_removed)
│   ├── comment.py                 # Comment (body, parent_id for nesting, is_deleted)
│   ├── vote.py                    # Vote (user_id, target_id, target_type, value)
│   ├── community.py               # Community (name, slug, description, type, health_score)
│   ├── community_member.py        # CommunityMember (user_id, community_id, role)
│   ├── email_token.py             # EmailToken (token, purpose, user_id, expires_at)
│   ├── refresh_token.py           # RefreshToken (token, user_id, expires_at, revoked_at)
│   └── notification.py            # Notification (recipient_id, actor_id, type, is_read)
│
├── repositories/                  # Data access layer (9 repos)
│   ├── user.py                    # CRUD + search + karma update
│   ├── post.py                    # CRUD + feed queries + stats + tag filtering
│   ├── comment.py                 # CRUD + threaded queries
│   ├── vote.py                    # Cast/flip/undo + atomic score updates
│   ├── community.py               # CRUD + health score update
│   ├── community_member.py        # Join/leave + role management + ban tracking
│   ├── email_token.py             # Token CRUD + expiry cleanup
│   ├── refresh_token.py           # Token CRUD + revocation
│   └── notification.py            # CRUD + unread count + mark read
│
├── services/                      # Business logic (12 services)
│   ├── user.py                    # Profile management
│   ├── post.py                    # Post CRUD + feed + moderation
│   ├── comment.py                 # Comment CRUD + nesting + notifications
│   ├── vote.py                    # Voting logic + karma updates
│   ├── community.py               # Community lifecycle + memberships
│   ├── community_health_service.py # Health score calculation (5 weighted signals)
│   ├── dashboard.py               # Admin/mod/member dashboard aggregation
│   ├── email_token.py             # Email token generation + validation
│   ├── notification.py            # Notification creation + read tracking
│   ├── search.py                  # Full-text search (LIKE queries)
│   ├── token.py                   # Refresh token rotation + revocation
│   └── vote.py                    # Vote processing + atomic score updates
│
├── schemas/                       # Pydantic v2 DTOs (10 files)
│   ├── user.py                    # UserCreate, UserResponse, LoginRequest, TokenResponse, etc.
│   ├── post.py                    # PostCreate, PostResponse, PostUpdate
│   ├── comment.py                 # CommentCreate, CommentResponse
│   ├── vote.py                    # VoteCreate, VoteResponse
│   ├── community.py               # CommunityCreate, CommunityResponse
│   ├── dashboard.py               # AdminDashboard, ModDashboard, MemberDashboard
│   ├── email_token.py             # EmailTokenCreate
│   ├── notification.py            # NotificationResponse
│   ├── search.py                  # SearchResponse
│   └── vote.py                    # VoteCreate, VoteResponse
│
├── routers/                       # HTTP endpoints (10 routers)
│   ├── auth.py                    # /auth — register, login, logout, refresh, verify email, password reset
│   ├── post.py                    # /posts — CRUD, feed, moderation, tags
│   ├── comment.py                 # /comments — CRUD, threaded display
│   ├── vote.py                    # /votes — cast/flip/undo
│   ├── community.py               # /communities — CRUD, join/leave, roles, banning
│   ├── user.py                    # /users — profiles
│   ├── websocket.py               # /ws — WebSocket connections
│   ├── search.py                  # /search — full-text search
│   ├── notification.py            # /notifications — list, read, mark all read
│   └── dashboard.py               # /dashboard — admin, moderator, member views
│
└── jobs/                          # APScheduler background jobs
    ├── scheduler.py               # AsyncIOScheduler setup, start/stop on lifespan
    ├── health_score_job.py         # Recalculate community health scores (every 24h)
    ├── token_cleanup_job.py        # Delete expired email tokens (every 24h)
    └── refresh_token_cleanup_job.py # Delete expired refresh tokens (every 24h)
```

---

## Models

| Model | Key Fields | Notes |
|-------|-----------|-------|
| **User** | id (UUID), username, email, hashed_password, role, karma, is_active, is_verified | Platform-wide auth |
| **Post** | id (UUID), title, body, post_type (TEXT/LINK/IMAGE), vote_score, is_removed, author_id, community_id | Supports text, link, and media posts |
| **Comment** | id (UUID), body, author_id, post_id, parent_id, is_deleted | Self-referential FK for nesting |
| **Vote** | id (UUID), user_id, target_id, target_type (POST/COMMENT), value (UP/DOWN) | Polymorphic — works on both posts and comments |
| **Community** | id (UUID), name, slug, description, type (PUBLIC/PRIVATE), health_score, creator_id | `health_score` nullable until first job run |
| **CommunityMember** | id (UUID), user_id, community_id, role (CREATOR/MODERATOR/MEMBER) | Unique constraint on (user_id, community_id) |
| **EmailToken** | id (UUID), token, purpose (VERIFY/RESET), user_id, expires_at | Deleted on use |
| **RefreshToken** | id (UUID), token, user_id, expires_at, revoked_at | Revoked via `revoked_at` timestamp |
| **Notification** | id (UUID), recipient_id, actor_id, type, post_id, comment_id, is_read | Types: COMMENT_ON_POST, REPLY_TO_COMMENT |

---

## Features

| Feature | Router | Service |
|---------|--------|---------|
| User registration + email verification | `auth.py` | `user.py`, `email_token.py` |
| JWT login + refresh token rotation | `auth.py` | `token.py` |
| Password reset via email | `auth.py` | `email_token.py` |
| User profiles | `user.py` | `user.py` |
| Community CRUD | `community.py` | `community.py` |
| Community membership (join/leave) | `community.py` | `community.py` |
| Community health score | — (background job) | `community_health_service.py` |
| Post CRUD (text/image/link) | `post.py` | `post.py` |
| Comment CRUD (nested/threaded) | `comment.py` | `comment.py` |
| Voting (posts + comments) | `vote.py` | `vote.py` |
| Karma tracking | — (triggered by votes) | `vote.py` → `user.py` |
| Admin dashboard | `dashboard.py` | `dashboard.py` |
| Moderator dashboard | `dashboard.py` | `dashboard.py` |
| Member dashboard | `dashboard.py` | `dashboard.py` |
| WebSockets (real-time) | `websocket.py` | `connection_manager.py` |
| Role-based access (ADMIN/MEMBER) | — | `dependencies.py` |
| Community roles (CREATOR/MOD/MEMBER) | `community.py` | `community.py` |
| Rate limiting (login) | — | `rate_limiter.py` |
| Search (posts/communities/users) | `search.py` | `search.py` |
| Notifications | `notification.py` | `notification.py` |
| Token blacklist (logout) | — | `redis.py` |

---

## Running the Monolith

### Prerequisites
- Python 3.13+
- [uv](https://docs.astral.sh/uv/)
- Redis (for rate limiting + token blacklist)
- SMTP credentials (for email features)

### Setup

```bash
# Install dependencies
uv sync

# Run Alembic migrations
uv run alembic upgrade head

# Start Redis (if using Docker)
docker run -d --name reddit-redis -p 6379:6379 redis:latest

# Start the server
uv run uvicorn src.main:app --reload --port 8000
```

### Using Docker

```bash
docker build -t reddit-clone .
docker compose up -d redis
docker run -p 8000:8000 --env-file .env reddit-clone
```

### API Docs

Once running, visit: **http://localhost:8000/docs** (Swagger UI)

---

## How This Differs from the Microservices Version

| Aspect | Monolith (`/src/`) | Microservices (`/services/`) |
|--------|-------------------|------------------------------|
| **Database** | SQLite (aiosqlite) | PostgreSQL 16 (asyncpg), one DB per service |
| **Process model** | Single FastAPI process | 6 independent services |
| **Communication** | Direct function calls | RabbitMQ events + HTTP cross-service calls |
| **Auth** | JWT decoded in every endpoint | JWT decoded once at API Gateway |
| **Real-time** | WebSocket in same process | Platform Service owns all WebSockets |
| **Search** | LIKE queries on same DB | Dedicated search tables in Platform Service |
| **Notifications** | Created in comment service | Platform Service consumes events via RabbitMQ |
| **Deployment** | Single container | Docker Compose with 9 containers |
| **Scaling** | Scale entire app | Scale individual services independently |
