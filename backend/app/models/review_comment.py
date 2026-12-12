import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.code_review import CodeReview


class CommentType(str, enum.Enum):
    AI_SUGGESTION = "ai_suggestion"
    REVIEWER_NOTE = "reviewer_note"
    SYSTEM = "system"


class ReviewComment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "review_comments"

    code_review_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("code_reviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    finding_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("review_findings.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    comment_type: Mapped[CommentType] = mapped_column(
        Enum(CommentType, name="review_comment_type"),
        nullable=False,
        default=CommentType.AI_SUGGESTION,
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    author_name: Mapped[str | None] = mapped_column(String(120), nullable=True)

    code_review: Mapped["CodeReview"] = relationship(back_populates="comments")
