from email.message import EmailMessage
import re
from src.core.config import settings

import aiosmtplib

def generate_slug(title: str) -> str:
    slug = title.lower()
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    slug = re.sub(r'\s+', '-', slug)
    return slug.strip('-')


def build_comment_tree(comments: list) -> list:
    comment_map = {}

    for c in comments:
        comment_map[c.id] = {
            "id": c.id,
            "content": c.content if not c.is_deleted else "[deleted]",
            "author_id": c.author_id if not c.is_deleted else None,
            "post_id": c.post_id,
            "parent_id": c.parent_id,
            "path": c.path,
            "depth": c.depth,
            "vote_score": c.vote_score,
            "is_deleted": c.is_deleted,
            "is_edited": c.is_edited,
            "created_at": c.created_at,
            "replies": []
        }

    roots = []
    for c in comments:
        if c.parent_id is None:
            roots.append(comment_map[c.id])
        else:
            parent = comment_map[c.parent_id]
            parent["replies"].append(comment_map[c.id])
    
    return roots


async def send_email(to: str, subject: str, body: str):
    message = EmailMessage()
    message["From"] = settings.SMTP_USER
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    await aiosmtplib.send(
        message,
        hostname=settings.SMTP_HOST,
        port=settings.SMTP_PORT,
        username=settings.SMTP_USER,
        password=settings.SMTP_PASSWORD,
        start_tls=True,
    )