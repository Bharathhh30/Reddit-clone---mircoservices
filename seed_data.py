"""Seed script: creates 2 communities (Python, Java) with posts, comments, and votes,
then triggers health-score recalculation via the community service."""

import asyncio
import psycopg2
import httpx

BASE = "http://localhost:8000/api/v1"

USERS = [
    {"username": "alice", "name": "Alice", "email": "alice@example.com", "password": "Alice@1234"},
    {"username": "bob", "name": "Bob", "email": "bob@example.com", "password": "Bob@12345"},
    {"username": "charlie", "name": "Charlie", "email": "charlie@example.com", "password": "Charlie@1"},
]

COMMUNITIES = [
    {"title": "Python", "description": "Everything about Python programming – tips, libraries, projects, and more.", "community_type": "public"},
    {"title": "Java", "description": "Discuss Java, Spring Boot, JVM languages, and enterprise development.", "community_type": "public"},
]

POSTS = {
    "Python": [
        {"title": "Why Python is great for beginners", "body": "Python's simple syntax and huge community make it the best first language to learn."},
        {"title": "FastAPI vs Django – which to choose?", "body": "FastAPI is async-first and great for APIs. Django is batteries-included for full-stack. Choose based on your needs."},
        {"title": "Top 10 Python libraries in 2026", "body": "1. FastAPI  2. Pydantic  3. SQLAlchemy  4. Polars  5. Rich  6. Typer  7. httpx  8. Ruff  9. uv  10. Textual"},
        {"title": "Understanding Python decorators", "body": "Decorators wrap functions to add behavior. Use @functools.wraps to preserve metadata."},
        {"title": "Async programming in Python", "body": "asyncio lets you write concurrent code with async/await. Great for I/O-bound tasks."},
    ],
    "Java": [
        {"title": "Spring Boot 4 is here!", "body": "Spring Boot 4 brings native compilation, virtual threads support, and improved observability."},
        {"title": "Java records vs Kotlin data classes", "body": "Java records are more limited but integrate better with existing Java code. Kotlin data classes are more flexible."},
        {"title": "Understanding the JVM garbage collector", "body": "ZGC and Shenandoah provide sub-millisecond pause times. Choose based on your latency requirements."},
        {"title": "Building microservices with Quarkus", "body": "Quarkus offers fast startup and low memory footprint, perfect for containerized microservices."},
    ],
}

COMMENTS = {
    "Python": [
        ["Totally agree! Python was my first language too.", "The community is amazing, so many resources."],
        ["I prefer FastAPI for new projects. The auto docs are a game changer.", "Django admin is underrated though."],
        ["Polars is a game changer for data processing!", "Where's NumPy on this list?"],
        ["Great explanation! functools.wraps is often forgotten.", "Class-based decorators are also useful."],
        ["asyncio + httpx is my go-to stack.", "Don't forget about trio as an alternative."],
    ],
    "Java": [
        ["Virtual threads are incredible for throughput.", "Finally no more reactive boilerplate!"],
        ["I still prefer Kotlin for Android development.", "Records are good enough for DTOs."],
        ["ZGC is the future of Java GC.", "We switched to ZGC and saw 10x improvement in tail latencies."],
        ["Quarkus with GraalVM native image is blazing fast.", "How does it compare to Micronaut?"],
    ],
}


async def main():
    async with httpx.AsyncClient(base_url=BASE, timeout=30) as client:
        tokens: dict[str, str] = {}

        # --- Register users ---
        print("=== Registering users ===")
        for u in USERS:
            r = await client.post("/auth/register", json=u)
            if r.status_code == 201:
                print(f"  Registered {u['username']}")
            else:
                print(f"  {u['username']}: {r.status_code} (may already exist)")

        # --- Verify emails directly in DB ---
        print("\n=== Verifying emails in DB ===")
        conn = psycopg2.connect(host="localhost", port=5433, dbname="auth_db", user="postgres", password="postgres")
        conn.autocommit = True
        cur = conn.cursor()
        for u in USERS:
            cur.execute("UPDATE users SET is_verified = true WHERE email = %s", (u["email"],))
            print(f"  Verified {u['email']}")
        cur.close()
        conn.close()

        # --- Login users ---
        print("\n=== Logging in users ===")
        for u in USERS:
            r = await client.post("/auth/login", json={"email": u["email"], "password": u["password"]})
            if r.status_code == 200:
                tokens[u["username"]] = r.json()["access_token"]
                print(f"  Logged in {u['username']}")
            else:
                print(f"  Login failed for {u['username']}: {r.status_code} {r.text}")
                return

        def auth(username: str):
            return {"Authorization": f"Bearer {tokens[username]}"}

        # --- Create communities (alice creates both) ---
        print("\n=== Creating communities ===")
        community_ids: dict[str, str] = {}
        for c in COMMUNITIES:
            r = await client.post("/communities/", json=c, headers=auth("alice"))
            if r.status_code == 201:
                community_ids[c["title"]] = r.json()["id"]
                print(f"  Created community r/{r.json()['slug']}")
            else:
                # might already exist – fetch by slug
                slug = c["title"].lower().replace(" ", "-")
                r2 = await client.get(f"/communities/{slug}")
                if r2.status_code == 200:
                    community_ids[c["title"]] = r2.json()["id"]
                    print(f"  Community r/{slug} already exists (id={community_ids[c['title']]})")
                else:
                    print(f"  Failed to create/find community {c['title']}: {r.status_code} {r.text}")
                    return

        # --- Other users join communities ---
        print("\n=== Joining communities ===")
        for username in ["bob", "charlie"]:
            for cname, cid in community_ids.items():
                r = await client.post(f"/communities/{cid}/join", headers=auth(username))
                print(f"  {username} joined r/{cname.lower()} ({r.status_code})")

        # --- Create posts ---
        print("\n=== Creating posts ===")
        post_ids: dict[str, list[str]] = {cname: [] for cname in community_ids}
        posters = ["alice", "bob", "charlie"]
        for cname, posts_list in POSTS.items():
            for i, p in enumerate(posts_list):
                poster = posters[i % len(posters)]
                payload = {**p, "community_id": community_ids[cname]}
                r = await client.post("/posts/", json=payload, headers=auth(poster))
                if r.status_code == 201:
                    post_ids[cname].append(r.json()["id"])
                    print(f"  Post in r/{cname.lower()}: \"{p['title'][:40]}\" by {poster}")
                else:
                    print(f"  Failed to create post: {r.status_code} {r.text}")

        # --- Add comments ---
        print("\n=== Adding comments ===")
        commenters = ["bob", "charlie", "alice"]
        for cname, comments_list in COMMENTS.items():
            for post_idx, post_comments in enumerate(comments_list):
                if post_idx >= len(post_ids[cname]):
                    break
                pid = post_ids[cname][post_idx]
                for ci, comment_text in enumerate(post_comments):
                    commenter = commenters[ci % len(commenters)]
                    r = await client.post(
                        "/comments/",
                        json={"content": comment_text, "post_id": pid},
                        headers=auth(commenter),
                    )
                    if r.status_code == 201:
                        print(f"  Comment on post {post_idx+1} in r/{cname.lower()} by {commenter}")
                    else:
                        print(f"  Failed comment: {r.status_code} {r.text}")

        # --- Add upvotes ---
        print("\n=== Adding upvotes ===")
        voters = ["alice", "bob", "charlie"]
        for cname, pids in post_ids.items():
            for pi, pid in enumerate(pids):
                for vi in range(2):
                    voter = voters[(pi + vi + 1) % len(voters)]
                    r = await client.post(
                        "/votes/",
                        json={"target_id": pid, "target_type": "post", "value": 1},
                        headers=auth(voter),
                    )
                    print(f"  {voter} upvoted post {pi+1} in r/{cname.lower()} ({r.status_code})")

        # --- Trigger health score recalculation ---
        print("\n=== Recalculating health scores ===")
        r = await client.post("/communities/health-scores/recalculate")
        if r.status_code == 200:
            print(f"  Health scores updated: {r.json()}")
        else:
            print(f"  Failed to recalculate: {r.status_code} {r.text}")

        # --- Verify by fetching communities ---
        print("\n=== Final community health scores ===")
        for cname in community_ids:
            slug = cname.lower()
            r = await client.get(f"/communities/{slug}")
            if r.status_code == 200:
                data = r.json()
                print(f"  r/{slug}: health_score={data.get('health_score')}, members={data.get('member_count')}, posts={data.get('post_count')}")

        print("\nDone! Refresh the frontend to see health scores.")


if __name__ == "__main__":
    asyncio.run(main())
