

from datetime import datetime
import uuid

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Enum as SAEnum, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.enums import PostType
from src.database import Base


class Post(Base):
    __tablename__ = "posts"

    # uncomment when shifting to postgres
    # id: Mapped[uuid.UUID] = mapped_column(
    #     UUID(as_uuid=True),
    #     primary_key=True,
    #     default=uuid.uuid4
    # )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default= lambda: str(uuid.uuid4())
    )
    title: Mapped[str] = mapped_column(String,nullable=False)
    body: Mapped[str | None] = mapped_column(String, nullable=True)
    media_url: Mapped[str | None] = mapped_column(String, nullable=True)
    link_url: Mapped[str | None] = mapped_column(String, nullable=True)
    post_type: Mapped[PostType] = mapped_column(SAEnum(PostType), default=PostType.TEXT)
    community_id: Mapped[str] = mapped_column(String(36), ForeignKey("communities.id", ondelete="CASCADE"))
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    vote_score: Mapped[int] = mapped_column(Integer, default=0) 
    comment_count: Mapped[int] = mapped_column(Integer, default=0)
    is_removed: Mapped[bool] = mapped_column(Boolean, default=False)
    removed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"),nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )