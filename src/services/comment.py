
from typing import List

from fastapi import HTTPException
from src.services.notification import NotificationService
from sqlalchemy.ext.asyncio import AsyncSession
import uuid
from src.core.enums import CommunityRole, NotificationType
from src.core.utils import build_comment_tree
from src.models.comment import Comment
from src.repositories.comment import CommentRepository
from src.repositories.community_member import CommunityMemberRepository
from src.repositories.post import PostRepository
from src.schemas.comment import CommentCreate, CommentUpdate
from src.core.connection_manager import manager


class CommentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.post_repo = PostRepository(db)
        self.comment_repo = CommentRepository(db)
        self.member_repo = CommunityMemberRepository(db)


    async def create_comment(self, comment: CommentCreate, author_id: str) -> Comment:

        post = await self.post_repo.get_by_id(comment.post_id)
        if not post:
            raise HTTPException(status_code=404, detail="post not found")
        
        member = await self.member_repo.get_member(author_id, post.community_id)
        if not member:
            raise HTTPException(status_code=403, detail="unauthorized, not a member of this community")
        
        comment_id = str(uuid.uuid4())
        parent = None
        if comment.parent_id:
            parent = await self.comment_repo.get_by_id(comment.parent_id)
            if not parent:
                raise HTTPException(status_code=404, detail="Parent comment not found")
            path = parent.path + "/" + comment_id
            depth = parent.depth + 1

        else:
            path = comment_id
            depth = 0
        
        comment_create = await self.comment_repo.create_comment(comment, author_id, path, depth, comment_id)

        if comment_create.author_id != post.author_id:
            await NotificationService(self.db).create_notification(post.author_id, comment_create.author_id, notification_type=NotificationType.COMMENT_ON_POST, post_id=post.id, comment_id=comment_create.id)

        if parent and parent.author_id != author_id:
            await NotificationService(self.db).create_notification(parent.author_id, author_id, notification_type=NotificationType.REPLY_TO_COMMENT, post_id=post.id, comment_id=comment_create.id)

        post.comment_count += 1
        await self.db.commit()
        await self.db.refresh(post)
        await self.db.refresh(comment_create)

        message = {
            "event_type": "new_comment",
            "data": {
                "id": comment_create.id,
                "content": comment_create.content,
                "post_id": comment_create.post_id,
                "parent_id": comment_create.parent_id,
                "author_id": comment_create.author_id
            }
        }
        await manager.broadcast(comment.post_id, message)

        return comment_create
        
    async def get_comments_for_post(self, post_id: str) -> List[Comment]:
        post = await self.post_repo.get_by_id(post_id)
        if not post:
            raise HTTPException(status_code=404, detail="post not found")
    
        comments = await self.comment_repo.get_by_post(post_id)

        return build_comment_tree(comments)
    
    async def get_by_id(self, comment_id: str) -> Comment:
        comment = await self.comment_repo.get_by_id(comment_id)
        if not comment:
            raise HTTPException(status_code=404, detail="comment not found")
        return comment

    async def update_comment(self, comment_id: str, current_user_id: str, update: CommentUpdate) -> Comment:
        comment = await self.comment_repo.get_by_id(comment_id)
        if not comment:
            raise HTTPException(status_code=404, detail="comment not found")
        
        post = await self.post_repo.get_by_id(comment.post_id)
        if not post:
            raise HTTPException(status_code=404, detail="post not found")
        
        if comment.author_id != current_user_id:
            raise HTTPException(status_code=403, detail="unauthorized to update comment")
        
        if comment.is_deleted:
            raise HTTPException(status_code=400, detail="cannot edit deleted comment")
        
        
        updated = await self.comment_repo.update_comment(update, comment_id)

        await manager.broadcast(post.id, {
            "event_type": "comment_updated",
            "data": {
                "id": updated.id,
                "content": updated.content,
                "post_id": updated.post_id,
            }
        })

        return updated

    async def delete_comment(self, comment_id: str, current_user_id: str) -> bool:
        
        comment = await self.comment_repo.get_by_id(comment_id)
        if not comment:
            raise HTTPException(status_code=404, detail="comment not found")
        
        post = await self.post_repo.get_by_id(comment.post_id)
        if not post:
            raise HTTPException(status_code=404, detail="post not found")
        
        member = await self.member_repo.get_member(current_user_id, post.community_id)
        if not member:
            raise HTTPException(status_code=403, detail="not a member")
        
        if member.role not in [CommunityRole.CREATOR, CommunityRole.MODERATOR] and comment.author_id != current_user_id: # if user is creator/ moderator he can delete i guess
            raise HTTPException(status_code=403, detail="Not authorized to delete this comment")
        
        await self.comment_repo.soft_delete_comment(comment_id)
        post.comment_count -= 1

        await self.db.commit()
        await self.db.refresh(post)
        await self.db.refresh(comment)

        await manager.broadcast(post.id, {
            "event_type": "comment_deleted",
            "data": {
                "id": comment_id,
                "post_id": post.id,
            }
        })

        return True