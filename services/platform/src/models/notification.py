import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Boolean, JSON
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    recipient_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    actor_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    notification_type: Mapped[str] = mapped_column(String(30), nullable=False)
    # Generic target — post_id or comment_id depending on type
    target_id: Mapped[uuid.UUID] = mapped_column(nullable=True)
    target_type: Mapped[str | None] = mapped_column(String(10), nullable=True)
    post_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    extra_data: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
