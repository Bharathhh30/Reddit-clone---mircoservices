import uuid
from sqlalchemy import UniqueConstraint, DateTime, Enum as SAEnum, func
from sqlalchemy.orm import Mapped, mapped_column
from ..database import Base
from ..core.enums import VoteType, VoteValue


class Vote(Base):
    __tablename__ = "votes"
    __table_args__ = (
        UniqueConstraint("user_id", "target_id", "target_type", name="uq_user_vote"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    target_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    target_type: Mapped[VoteType] = mapped_column(SAEnum(VoteType), nullable=False)
    value: Mapped[VoteValue] = mapped_column(SAEnum(VoteValue), nullable=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
