

from datetime import datetime
import uuid

from src.core.enums import NotificationType
from sqlalchemy import Boolean, DateTime, ForeignKey, String, Enum as SAEnum, func
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class Notification(Base):
    __tablename__ = "notifications"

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

    recipient_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    actor_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    notification_type: Mapped[NotificationType] = mapped_column(SAEnum(NotificationType))
    post_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("posts.id", ondelete="CASCADE"), nullable=True)
    comment_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("comments.id", ondelete="CASCADE"), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )