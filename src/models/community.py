

from datetime import datetime
import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Enum as SAEnum, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.enums import CommunityType
from src.database import Base



class Community(Base):
    __tablename__ = "communities"

    # uncomment when shifting to postgres
    # id: Mapped[uuid.UUID] = mapped_column(
    #     UUID(as_uuid=True),
    #     primary_key=True,
    #     default=uuid.uuid4
    # )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    title: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String,nullable=True)
    rules: Mapped[str | None] = mapped_column(String, nullable=True)
    creator_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    avatar_url: Mapped[str | None] = mapped_column(String,nullable=True)
    community_type: Mapped[CommunityType] = mapped_column(SAEnum(CommunityType), default=CommunityType.PUBLIC)
    karma_threshold: Mapped[int] = mapped_column(Integer, default=0)
    member_count : Mapped[int] = mapped_column(Integer, default=0)
    post_count: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(default=True)
    health_score: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

