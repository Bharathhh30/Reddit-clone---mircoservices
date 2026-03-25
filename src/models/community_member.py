

from datetime import datetime
import uuid

from sqlalchemy import DateTime, ForeignKey, String, func, UniqueConstraint, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from src.core.enums import CommunityRole
from src.database import Base


class CommunityMember(Base):
    __tablename__ = "communitymembers"

    __table_args__ = (
        UniqueConstraint("user_id", "community_id", name="uq_user_community"),
    )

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

    user_id: Mapped[str] = mapped_column(String(36),ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    community_id: Mapped[str] = mapped_column(String(36),ForeignKey("communities.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[CommunityRole] = mapped_column(SAEnum(CommunityRole), default=CommunityRole.MEMBER, nullable=False)
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )