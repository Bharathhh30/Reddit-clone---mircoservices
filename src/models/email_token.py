

import uuid
from datetime import datetime
from core.enums import TokenPurpose
from database import Base
from sqlalchemy import DateTime, ForeignKey, String, Enum as SAEnum, func
from sqlalchemy.orm import Mapped, mapped_column


class EmailToken(Base):
    __tablename__ = "email_tokens"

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

    token: Mapped[str] = mapped_column(String,nullable=False, unique=True)

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE")
    )

    purpose: Mapped[TokenPurpose] = mapped_column(SAEnum(TokenPurpose), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
            DateTime(timezone=True), server_default=func.now()
        )