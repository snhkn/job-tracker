from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import Text, JSON, String, ForeignKey
from datetime import date

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    job_applications: Mapped[list["JobApplication"]] = relationship(
        back_populates="user"
    )

class JobApplication(Base):
    __tablename__ = "job_applications"

    id : Mapped[int] = mapped_column(primary_key = True)
    company : Mapped[str]
    position : Mapped[str]
    job_url: Mapped[str | None]
    status: Mapped[str]
    date_applied: Mapped[date | None]
    job_description: Mapped[str | None]
    location: Mapped[str | None]
    salary: Mapped[str | None]
    notes: Mapped[str | None]
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_skills: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True
    )

    user: Mapped["User | None"] = relationship(
        back_populates="job_applications"
    )