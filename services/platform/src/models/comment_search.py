import uuid
from datetime import datetime
from sqlalchemy import String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class CommentSearch(Base):
    __tablename__ = "comment_search"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    comment_id: Mapped[uuid.UUID] = mapped_column(unique=True, index=True, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    post_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    post_title: Mapped[str] = mapped_column(String(300), nullable=False)
    author_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    community_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
