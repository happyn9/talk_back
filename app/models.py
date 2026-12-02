from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, Column, DateTime, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

CONTENT_TYPES = ("video", "preaching", "teaching", "podcast", "bible_story", "testimony")
STATUSES = ("draft", "to_review", "published", "archived")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


content_categories = Table(
    "content_categories", Base.metadata,
    Column("content_id", ForeignKey("contents.id", ondelete="CASCADE"), primary_key=True),
    Column("category_id", ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True),
)
content_speakers = Table(
    "content_speakers", Base.metadata,
    Column("content_id", ForeignKey("contents.id", ondelete="CASCADE"), primary_key=True),
    Column("speaker_id", ForeignKey("speakers.id", ondelete="CASCADE"), primary_key=True),
)


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    # {"fr": {"name": "..."}, "en": {...}, "sw": {...}}
    translations: Mapped[dict] = mapped_column(JSON, default=dict)
    position: Mapped[int] = mapped_column(Integer, default=0)


class Speaker(Base):
    __tablename__ = "speakers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    translations: Mapped[dict] = mapped_column(JSON, default=dict)  # bio par langue


class Show(Base):
    """Emission (serie editoriale) : regroupement de contenus. Ce n'est pas une chaine TV : ni direct ni grille."""
    __tablename__ = "shows"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    # {"fr": {"name": "...", "description": "..."}, "en": {...}, "sw": {...}}
    translations: Mapped[dict] = mapped_column(JSON, default=dict)
    poster_url: Mapped[str | None] = mapped_column(String(500))  # affiche verticale (optionnelle)
    position: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Content(Base):
    __tablename__ = "contents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Identifiant externe distinct de l'identifiant interne (portabilite)
    youtube_video_id: Mapped[str | None] = mapped_column(String(32), unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    content_type: Mapped[str] = mapped_column(String(20), default="video", index=True)
    title: Mapped[str] = mapped_column(String(300))
    description: Mapped[str] = mapped_column(Text, default="")
    thumbnail_url: Mapped[str | None] = mapped_column(String(500))
    original_language: Mapped[str] = mapped_column(String(8), default="fr")
    # {"en": {"title": "...", "description": "..."}, "sw": {...}}
    translations: Mapped[dict] = mapped_column(JSON, default=dict)
    subtitle_languages: Mapped[list] = mapped_column(JSON, default=list)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    # Statut editorial controle par Talk The Talk, pas par la visibilite YouTube
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    featured_position: Mapped[int | None] = mapped_column(Integer)
    bible_reference: Mapped[str | None] = mapped_column(String(200))
    ai_generated: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    show_id: Mapped[int | None] = mapped_column(ForeignKey("shows.id", ondelete="SET NULL"), index=True)
    show: Mapped["Show | None"] = relationship(lazy="selectin")
    categories: Mapped[list[Category]] = relationship(secondary=content_categories, lazy="selectin")
    speakers: Mapped[list[Speaker]] = relationship(secondary=content_speakers, lazy="selectin")
