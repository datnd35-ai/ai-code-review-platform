from sqlalchemy import Boolean, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin


class LLMPinnedModel(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "llm_pinned_models"
    __table_args__ = (
        UniqueConstraint(
            "provider",
            "model",
            name="uq_llm_pinned_models_provider_model",
        ),
    )

    provider: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
