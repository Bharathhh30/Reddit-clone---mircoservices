# Reddit Clone — Backend API

A full-featured Reddit-style backend built with **FastAPI**, **async SQLAlchemy 2.0**, **SQLite** (→ PostgreSQL in production), **Redis**, **WebSockets**, and **Alembic** migrations.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | FastAPI |
| ORM | SQLAlchemy 2.0 (async) |
| Database | SQLite (dev) → PostgreSQL (prod via asyncpg) |
| Migrations | Alembic |
| Auth | JWT (python-jose) + bcrypt (passlib) |
| Cache / Blacklist | Redis (aioredis) |
| Real-time | WebSockets (FastAPI native) |
| Email | aiosmtplib + Mailtrap (dev) |
| Background Jobs | APScheduler (AsyncIOScheduler) |
| Validation | Pydantic v2 + pydantic-settings |
| Package Manager | uv |
| Testing | pytest + httpx |

---

## Architecture

This project follows a strict **layered architecture** enforced across every feature:

```
HTTP Request
     │
     ▼
┌─────────────┐
│   Router    │  ← Validates HTTP (path params, query params, auth)
│  (FastAPI)  │    Uses Annotated dependency injection
└──────┬──────┘
       │ calls
       ▼
┌─────────────┐
│   Service   │  ← Business logic, authorization, orchestration
│   Layer     │    Raises HTTPExceptions, triggers side-effects
└──────┬──────┘
       │ calls
       ▼
┌─────────────┐
│ Repository  │  ← All DB queries live here, owns commits
│   Layer     │    Returns ORM objects, no business logic
└──────┬──────┘
       │ uses
       ▼
┌─────────────┐
│  SQLAlchemy │  ← Async session, models, relationships
│   Models    │
└─────────────┘
```

### Design Patterns Used

| Pattern | Where |
|---------|-------|
| **Repository Pattern** | All `src/repositories/` — isolates DB queries |
| **Service Layer Pattern** | All `src/services/` — centralized business logic |
| **Dependency Injection** | `src/core/dependencies.py` — FastAPI `Depends()` + `Annotated` |
| **DTO Pattern** | All `src/schemas/` — Pydantic v2 models as Data Transfer Objects |
| **Singleton** | `ConnectionManager` — single WebSocket room manager instance |
| **Factory Pattern** | `get_*_service()` functions in `dependencies.py` |

---

## Real-time Architecture (WebSockets)

```
Client A ──────ws─────┐
Client B ──────ws─────┤──► ConnectionManager ──► room dict
Client C ──────ws─────┘         │
                                 │
             ┌───────────────────┼───────────────────┐
             ▼                   ▼                   ▼
      Post Rooms          Community Rooms       User Rooms
  rooms[post_id]     community_rooms[id]    user_rooms[user_id]
  ─────────────       ──────────────────    ─────────────────
  • new_comment        • new_post            • notification
  • comment_updated    • vote_update (post)
  • comment_deleted
  • vote_update
    (post + comment)
```

**WebSocket Endpoints:**

| URL | Room type | Events received |
|-----|-----------|----------------|
| `ws://host/ws/posts/{post_id}?token=` | Post room | `new_comment`, `comment_updated`, `comment_deleted`, `vote_update` |
| `ws://host/ws/communities/{community_id}?token=` | Community room | `new_post`, `vote_update` |
| `ws://host/ws/notifications?token=` | User room | `notification` |

---

## Request Flow — Example: Cast a Vote

```
POST /vote/
     │
     ▼
vote_router.cast_vote()
     │  injects current_user + VoteService
     ▼
VoteService.cast_vote()
     ├── VoteRepository.get_vote()          ← check if vote exists
     ├── VoteRepository.create/update/delete_vote()
     ├── target.vote_score +=/-= delta      ← update ORM object
     ├── db.commit()
     ├── UserRepository.update_karma()      ← author's karma
     ├── manager.broadcast_community()      ← live community feed
     └── manager.broadcast()               ← live post feed
```

---

## Notification Flow

```
CommentService.create_comment()
      │
      ├── post.author != commenter?
      │         └── NotificationService.create_notification(COMMENT_ON_POST)
      │                   ├── NotificationRepository.create_notification()  ← DB
      │                   └── manager.send_to_user(recipient_id, payload)   ← WebSocket
      │
      └── parent comment exists?
                └── NotificationService.create_notification(REPLY_TO_COMMENT)
                          ├── NotificationRepository.create_notification()
                          └── manager.send_to_user(...)
```

---

## Community Health Score Formula

Runs every 24 hours via APScheduler:

```
health_score = (post_frequency   × 0.30)
             + (engagement        × 0.30)
             + (member_count      × 0.20)
             + (vote_positivity   × 0.10)
             + (member_growth     × 0.10)

Each signal = min(raw_value / max_reference, 1.0)

MAX references:
  posts/week = 10    avg_comments/post = 5
  members    = 1000  avg_vote_score    = 10
  new_members/week = 50
```

---

## Folder Structure

```
reddit-clone/
├── alembic/                        # Database migration configuration
│   ├── env.py                      # Imports all models, configures autogenerate
│   ├── script.py.mako              # Migration file template
│   └── versions/                   # All generated migration files
│
├── scripts/
│   └── make_admin.py               # One-off script to elevate a user to ADMIN role
│
├── src/
│   ├── main.py                     # FastAPI app entry point; includes all routers; lifespan scheduler
│   ├── database.py                 # Async engine, SessionLocal, Base, get_db dependency
│   │
│   ├── core/                       # Cross-cutting concerns shared across all layers
│   │   ├── config.py               # Pydantic Settings — reads .env (DB, JWT, SMTP, Redis)
│   │   ├── dependencies.py         # All FastAPI Annotated dependencies (current_user, services)
│   │   ├── enums.py                # All Enum definitions (UserRole, VoteType, PostType, etc.)
│   │   ├── security.py             # Password hashing, JWT creation and decoding
│   │   ├── connection_manager.py   # WebSocket room manager singleton (post/community/user rooms)
│   │   ├── rate_limiter.py         # Redis-backed login rate limiter (5 attempts per 15 min)
│   │   ├── redis.py                # Redis client, token blacklist helpers
│   │   └── utils.py               # Slug generator, comment tree builder, async email sender
│   │
│   ├── models/                     # SQLAlchemy ORM models (one file per table)
│   │   ├── user.py                 # User — auth, karma, role, profile
│   │   ├── community.py            # Community — title, slug, type, health_score, post/member counts
│   │   ├── community_member.py     # CommunityMember — user↔community join with role
│   │   ├── post.py                 # Post — content, type, vote_score, removed flag
│   │   ├── comment.py              # Comment — threaded via path/depth, soft-delete
│   │   ├── vote.py                 # Vote — unique per (user, target, type)
│   │   ├── email_token.py          # EmailToken — verification and password reset
│   │   ├── refresh_token.py        # RefreshToken — JWT refresh with revoke support
│   │   └── notification.py         # Notification — typed events between users
│   │
│   ├── schemas/                    # Pydantic v2 DTOs for request/response validation
│   │   ├── user.py                 # UserCreate, UserUpdate, UserResponse, login/auth schemas
│   │   ├── community.py            # CommunityCreate, CommunityUpdate, CommunityResponse
│   │   ├── post.py                 # PostCreate, PostUpdate, PostResponse
│   │   ├── comment.py              # CommentCreate, CommentUpdate, CommentResponse (nested)
│   │   ├── vote.py                 # VoteCreate
│   │   ├── email_token.py          # VerifyEmailRequest, ForgotPasswordRequest, ResetPasswordRequest
│   │   ├── notification.py         # NotificationResponse
│   │   ├── search.py               # SearchResponse (posts + communities + users)
│   │   └── dashboard.py            # AdminDashboardResponse, ModeratorDashboardResponse, MemberDashboardResponse
│   │
│   ├── repositories/               # All database queries; own DB commits; return ORM objects
│   │   ├── user.py                 # CRUD + search + karma + dashboard counts
│   │   ├── community.py            # CRUD + search + health score + dashboard counts
│   │   ├── community_member.py     # Membership CRUD + role + weekly counts
│   │   ├── post.py                 # CRUD + search + top posts + removed/author counts
│   │   ├── comment.py              # CRUD + soft delete + threaded fetch + user counts
│   │   ├── vote.py                 # Get/create/update/delete vote (session-level ops)
│   │   ├── email_token.py          # Create/get/delete email tokens + expired cleanup
│   │   ├── refresh_token.py        # Create/get/revoke refresh tokens + expired cleanup
│   │   └── notification.py         # Create/fetch/mark-read notifications
│   │
│   ├── services/                   # Business logic, authorization, side-effects
│   │   ├── user.py                 # User CRUD with uniqueness checks and password hashing
│   │   ├── community.py            # Community lifecycle + membership management
│   │   ├── post.py                 # Post creation (karma check, type detection, WS broadcast)
│   │   ├── comment.py              # Comment creation (tree path, notifications, WS broadcasts)
│   │   ├── vote.py                 # Vote casting (score update, karma update, WS broadcast)
│   │   ├── email_token.py          # Email verification and password reset flows
│   │   ├── token.py                # Refresh token issuance, rotation, revocation
│   │   ├── search.py               # Multi-entity search routing
│   │   ├── notification.py         # Notification persistence + real-time WS push
│   │   ├── dashboard.py            # Admin/moderator/member dashboard data assembly
│   │   └── community_health_service.py  # Health score calculation and persistence
│   │
│   ├── routers/                    # FastAPI route definitions; thin — delegate to services
│   │   ├── auth.py                 # /auth/* — register, login, logout, token refresh, email flows
│   │   ├── user.py                 # /users/* — profile, posts, communities
│   │   ├── community.py            # /communities/* — CRUD, join, leave, members
│   │   ├── post.py                 # /posts/* — CRUD, feed, comments view
│   │   ├── comment.py              # /comments/* — CRUD
│   │   ├── vote.py                 # /vote/ — cast vote
│   │   ├── search.py               # /search/ — public search
│   │   ├── notification.py         # /notifications/* — list, counts, mark read
│   │   ├── dashboard.py            # /dashboard/* — admin, moderator, member views
│   │   └── websocket.py            # /ws/* — post room, community room, notifications room
│   │
│   └── jobs/                       # APScheduler background tasks
│       ├── scheduler.py            # Creates AsyncIOScheduler; start/stop hooks for lifespan
│       ├── health_score_job.py     # Runs every 24h — recalculates community health scores
│       ├── token_cleanup_job.py    # Runs every 24h — deletes expired email tokens
│       └── refresh_token_cleanup_job.py  # Runs every 24h — deletes expired refresh tokens
│
├── tests/                          # pytest test suite (Phase 11)
├── alembic.ini                     # Alembic config pointing to src/database.py
├── pyproject.toml                  # Project metadata and dependencies (uv)
└── .env                            # Environment variables (not committed)
```

---

## API Endpoints Reference

### Auth — `/auth`
| Method | Path | Description |
|--------|------|-------------|
| POST | `/auth/register` | Register a new user |
| POST | `/auth/login` | Login — returns access + refresh tokens |
| POST | `/auth/logout` | Blacklist access token + revoke refresh token |
| POST | `/auth/refresh` | Get new access token from refresh token |
| GET | `/auth/me` | Get current user |
| POST | `/auth/send-verification-email` | Send email verification link |
| POST | `/auth/verify-email` | Verify email with token |
| POST | `/auth/forgot-password` | Send password reset email |
| POST | `/auth/reset-password` | Reset password with token |

### Users — `/users`
| Method | Path | Description |
|--------|------|-------------|
| GET | `/users/me` | Get own profile |
| PUT | `/users/me` | Update own profile |
| GET | `/users/me/posts` | Get own posts |
| GET | `/users/me/communities` | Get joined communities |
| GET | `/users/{username}` | Get public profile |

### Communities — `/communities`
| Method | Path | Description |
|--------|------|-------------|
| POST | `/communities/` | Create community |
| GET | `/communities/` | List all communities |
| GET | `/communities/{slug}` | Get community by slug |
| PUT | `/communities/{id}` | Update community (creator only) |
| DELETE | `/communities/{id}` | Delete community (creator only) |
| POST | `/communities/{id}/join` | Join community |
| DELETE | `/communities/{id}/leave` | Leave community |
| GET | `/communities/{id}/members` | List members |

### Posts — `/posts`
| Method | Path | Description |
|--------|------|-------------|
| POST | `/posts/` | Create post |
| GET | `/posts/` | Global feed |
| GET | `/posts/community/{id}` | Posts in a community |
| GET | `/posts/author/{id}` | Posts by an author |
| GET | `/posts/{id}` | Single post |
| PUT | `/posts/{id}` | Update post |
| DELETE | `/posts/{id}` | Delete post |
| GET | `/posts/{id}/comments` | Threaded comments for a post |

### Comments — `/comments`
| Method | Path | Description |
|--------|------|-------------|
| POST | `/comments/` | Create comment or reply |
| GET | `/comments/{id}` | Get single comment |
| PUT | `/comments/{id}` | Edit comment |
| DELETE | `/comments/{id}` | Soft-delete comment |

### Votes — `/vote`
| Method | Path | Description |
|--------|------|-------------|
| POST | `/vote/` | Cast / flip / remove vote on post or comment |

### Search — `/search`
| Method | Path | Description |
|--------|------|-------------|
| GET | `/search/?q=&type=all` | Search posts, communities, users (public) |

### Notifications — `/notifications`
| Method | Path | Description |
|--------|------|-------------|
| GET | `/notifications/` | List notifications |
| GET | `/notifications/unread-count` | Unread count |
| PATCH | `/notifications/read-all` | Mark all as read |
| PATCH | `/notifications/{id}/read` | Mark one as read |

### Dashboards — `/dashboard`
| Method | Path | Auth required |
|--------|------|--------------|
| GET | `/dashboard/admin` | `UserRole.ADMIN` |
| GET | `/dashboard/moderator/{community_id}` | Community `MODERATOR` or `CREATOR` |
| GET | `/dashboard/me` | Any logged-in user |

### WebSockets — `/ws`
| URL | Description |
|-----|-------------|
| `/ws/posts/{post_id}?token=` | Real-time comment and vote events for a post |
| `/ws/communities/{community_id}?token=` | Real-time new posts and vote events for a community |
| `/ws/notifications?token=` | Real-time personal notifications |

---

## Data Model Overview

```
User ──────────────────────────────┐
 │                                  │
 │ creates                          │ votes on
 ▼                                  ▼
Community ◄──── CommunityMember    Vote ──► Post
 │                   (role)               ──► Comment
 │ has
 ▼
Post ◄──────────────────── Author (User)
 │
 ├── Comment (threaded via path/depth)
 │       └── Comment (reply)
 │
 └── Vote

User ──► EmailToken   (verification / password reset)
User ──► RefreshToken (JWT rotation)
User ──► Notification (recipient ← actor)
```

---

## Security Features

| Feature | Implementation |
|---------|---------------|
| Password hashing | bcrypt via passlib |
| Auth | JWT (HS256), 30-min access tokens |
| Token refresh | Opaque refresh tokens (7-day) stored in DB |
| Logout | Access token blacklisted in Redis by TTL; refresh token revoked in DB |
| Rate limiting | 5 login attempts per IP per 15 min (Redis counter) |
| SQL injection | Prevented by SQLAlchemy parameterized queries |
| Private communities | Membership enforced at service layer before any data is returned |
| Role-based access | `UserRole` (site) + `CommunityRole` (per-community) enforced in services |

---

## Environment Variables (`.env`)

```env
DATABASE_URL=sqlite+aiosqlite:///./reddit.db
SECRET_KEY=your-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

SMTP_HOST=smtp.mailtrap.io
SMTP_PORT=587
SMTP_USER=your-mailtrap-user
SMTP_PASSWORD=your-mailtrap-password

REDIS_URL=redis://localhost:6379
```

---

## Running Locally

```bash
# Install dependencies
uv sync

# Activate virtual environment
.venv\Scripts\activate        # Windows
source .venv/bin/activate      # Linux/macOS

# Start Redis (Docker)
docker run -d --name reddit-redis -p 6379:6379 redis:latest

# Run migrations
python -m alembic upgrade head

# Start server
uvicorn src.main:app --reload

# Promote a user to admin
python scripts/make_admin.py <username>
```

Swagger UI available at: `http://localhost:8000/docs`

---

## Phase Completion

| Phase | Feature | Status |
|-------|---------|--------|
| 1 | Foundation — project structure, async DB, User model, JWT auth | ✅ |
| 2 | Communities, Posts, Comments, Votes, Memberships, Email Tokens | ✅ |
| 3 | Email verification, password reset | ✅ |
| 4 | WebSockets — real-time comments, votes, community feeds | ✅ |
| 5 | Background jobs — community health score, token cleanup | ✅ |
| 6 | Redis — refresh tokens, token blacklist, login rate limiting | ✅ |
| 7 | Search — posts, communities, users | ✅ |
| 8 | Notifications — DB persistence + real-time WebSocket push | ✅ |
| 9 | Dashboards — admin, moderator, member | ✅ |
| 10 | Docker + PostgreSQL swap | ⏳ |
| 11 | Testing — pytest + httpx | ⏳ |
