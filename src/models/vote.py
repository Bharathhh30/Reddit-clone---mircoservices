

from datetime import datetime
import uuid

from sqlalchemy import DateTime, ForeignKey, String, Enum as SAEnum, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.core.enums import VoteType, VoteValue
from src.database import Base


class Vote(Base):
    __tablename__ = "votes"

    __table_args__ = (
        UniqueConstraint("user_id", "target_id", "target_type", name="uq_user_vote"),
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
        default= lambda: str(uuid.uuid4())
    )

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    target_id: Mapped[str] = mapped_column(String, nullable=False)
    target_type: Mapped[VoteType] = mapped_column(SAEnum(VoteType))
    value: Mapped[VoteValue] = mapped_column(SAEnum(VoteValue), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )