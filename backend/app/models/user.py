from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.code_review import CodeReview
    from app.models.github_account import GitHubAccount
    from app.models.repository import Repository


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)

    github_accounts: Mapped[list["GitHubAccount"]] = relationship(
        back_populates="user",
        cascade="all,delete-orphan",
    )
    repositories: Mapped[list["Repository"]] = relationship(
        back_populates="owner",
        cascade="all,delete-orphan",
    )
    code_reviews: Mapped[list["CodeReview"]] = relationship(back_populates="requested_by")
