from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin


class Item(TimestampMixin, Base):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    domain: Mapped[str] = mapped_column(String(50), default="movie")
    title: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text)
    genres: Mapped[list[str]] = mapped_column(JSON, default=list)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    cast_members: Mapped[list[str]] = mapped_column(JSON, default=list)
    year: Mapped[int] = mapped_column(Integer)
    poster_url: Mapped[str] = mapped_column(String(512))
    language: Mapped[str] = mapped_column(String(32), default="en")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    metadata_row = relationship("ItemMetadata", back_populates="item", uselist=False, cascade="all, delete-orphan")
    ratings = relationship("Rating", back_populates="item", cascade="all, delete-orphan")
    interactions = relationship("Interaction", back_populates="item", cascade="all, delete-orphan")


class ItemMetadata(TimestampMixin, Base):
    __tablename__ = "item_metadata"

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"), unique=True, index=True)
    overview: Mapped[str] = mapped_column(Text)
    runtime_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    language: Mapped[str] = mapped_column(String(32), default="en")
    extra: Mapped[dict] = mapped_column(JSON, default=dict)

    item = relationship("Item", back_populates="metadata_row")

