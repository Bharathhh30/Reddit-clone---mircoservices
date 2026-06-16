import re
import uuid
from typing import List
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.comment import CommentRepository
from ..repositories.post import PostRepository
from ..repositories.vote import VoteRepository
from ..schemas.comment import CommentCreate, CommentUpdate, CommentResponse
from ..core.utils import build_comment_tree
from ..core.community_client import check_community_ban, check_community_membership, get_community_type
from ..core.rabbitmq import publish_comment_created
from ..core.enums import VoteType


class CommentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.comment_repo = CommentRepository(db)
        self.post_repo = PostRepository(db)
        self.vote_repo = VoteRepository(db)

    async def create_comment(
        self, data: CommentCreate, author_id: uuid.UUID, author_username: str = "", author_avatar_url: str = ""
    ) -> CommentResponse:
        post = await self.post_repo.get_by_id(data.post_id)
        if not post or post.is_removed:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
            )

        is_banned = await check_community_ban(post.community_id, author_id)
        if is_banned:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are banned from this community",
            )

        # Block non-members from commenting on private community posts
        community_type = await get_community_type(post.community_id)
        if community_type == "private":
            member = await check_community_membership(post.community_id, author_id)
            if not member:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You must be a member of this private community to comment",
                )

        depth = 0
        path = ""
        parent = None

        if data.parent_id:
            parent = await self.comment_repo.get_by_id(data.parent_id)
            if not parent or parent.post_id != data.post_id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Parent comment not found",
                )
            depth = parent.depth + 1
            # path will be set after creation using comment id
            comment = await self.comment_repo.create(
                post_id=data.post_id,
                author_id=author_id,
                author_username=author_username or None,
                author_avatar_url=author_avatar_url or None,
                parent_id=data.parent_id,
                path="temp",
                depth=depth,
                content=data.content,
            )
            comment = await self.comment_repo.update(
                comment, path=parent.path + "/" + str(comment.id)
            )
        else:
            comment = await self.comment_repo.create(
                post_id=data.post_id,
                author_id=author_id,
                author_username=author_username or None,
                author_avatar_url=author_avatar_url or None,
                parent_id=None,
                path="temp",
                depth=0,
                content=data.content,
            )
            comment = await self.comment_repo.update(
                comment, path=str(comment.id)
            )

        await self.post_repo.increment_comment_count(data.post_id)
        await self.db.commit()

        # Parse @mentions from comment body
        mentioned_usernames = list(set(re.findall(r'@(\w+)', comment.content)))

        await publish_comment_created(
            comment_id=str(comment.id),
            body=comment.content,
            post_id=str(post.id),
            post_title=post.title,
            author_id=str(author_id),
            post_author_id=str(post.author_id),
            parent_id=str(data.parent_id) if data.parent_id else None,
            parent_author_id=str(parent.author_id) if parent else None,
            community_id=str(post.community_id),
            created_at=comment.created_at.isoformat(),
            mentioned_usernames=mentioned_usernames,
        )

        resp = CommentResponse.model_validate(comment)
        resp.replies = []
        return resp

    async def get_post_comments(self, post_id: uuid.UUID, user_id: uuid.UUID | None = None) -> List[CommentResponse]:
        post = await self.post_repo.get_by_id(post_id)
        if not post or post.is_removed:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
            )

        # Block non-members from viewing comments on private community posts
        community_type = await get_community_type(post.community_id)
        if community_type == "private":
            if not user_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="This post belongs to a private community",
                )
            member = await check_community_membership(post.community_id, user_id)
            if not member:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="This post belongs to a private community",
                )

        comments = await self.comment_repo.list_by_post(post_id)

        # Look up the current user's votes for all comments in one query
        user_votes: dict[uuid.UUID, int] = {}
        if user_id:
            comment_ids = [c.id for c in comments]
            user_votes = await self.vote_repo.get_user_votes_for_targets(user_id, comment_ids, VoteType.COMMENT)

        # Build tree from ORM objects
        rows = []
        for c in comments:
            rows.append({
                "id": c.id,
                "content": c.content,
                "post_id": c.post_id,
                "author_id": c.author_id,
                "author_username": c.author_username,
                "author_avatar_url": c.author_avatar_url,
                "parent_id": c.parent_id,
                "path": c.path,
                "depth": c.depth,
                "vote_score": c.vote_score,
                "is_deleted": c.is_deleted,
                "is_edited": c.is_edited,
                "user_vote": user_votes.get(c.id),
                "created_at": c.created_at,
                "replies": [],
            })
        tree = build_comment_tree(rows)
        return [CommentResponse.model_validate(node) for node in tree]

    async def list_user_comments(
        self, author_id: uuid.UUID, limit: int = 20, offset: int = 0
    ) -> List[CommentResponse]:
        comments = await self.comment_repo.list_by_author(author_id, limit, offset)
        return [CommentResponse.model_validate(c) for c in comments]



    async def update_comment(
        self, comment_id: uuid.UUID, data: CommentUpdate, user_id: uuid.UUID
    ) -> CommentResponse:
        comment = await self.comment_repo.get_by_id(comment_id)
        if not comment or comment.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found"
            )
        if comment.author_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Not the comment author"
            )
        comment = await self.comment_repo.update(
            comment, content=data.content, is_edited=True
        )
        await self.db.commit()
        resp = CommentResponse.model_validate(comment)
        resp.replies = []
        return resp





    async def delete_comment(
        self, comment_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        comment = await self.comment_repo.get_by_id(comment_id)
        if not comment or comment.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found"
            )
        if comment.author_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Not the comment author"
            )
        await self.comment_repo.soft_delete(comment)
        await self.post_repo.decrement_comment_count(comment.post_id)
        await self.db.commit()
