from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CategoryOut(BaseModel):
    slug: str
    name: str


class SpeakerOut(BaseModel):
    slug: str
    name: str


class ShowRef(BaseModel):
    slug: str
    name: str


class ShowOut(BaseModel):
    slug: str
    name: str
    description: str
    poster_url: str | None
    video_count: int


class ContentOut(BaseModel):
    id: int
    slug: str
    youtube_video_id: str | None
    content_type: str
    title: str
    description: str
    thumbnail_url: str | None
    original_language: str
    # langue effectivement servie pour title/description (fallback = langue originale)
    language: str
    available_translations: list[str]
    subtitle_languages: list[str]
    published_at: datetime | None
    duration_seconds: int | None
    bible_reference: str | None
    ai_generated: bool
    show: ShowRef | None
    categories: list[CategoryOut]
    speakers: list[SpeakerOut]


class Page(BaseModel):
    items: list[ContentOut]
    total: int
    limit: int
    offset: int


class AdminContentOut(ContentOut):
    status: str
    is_featured: bool
    featured_position: int | None


class ContentPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content_type: str | None = None
    status: str | None = None
    title: str | None = Field(default=None, max_length=300)
    description: str | None = None
    original_language: str | None = None
    translations: dict[str, dict[str, str]] | None = None
    subtitle_languages: list[str] | None = None
    is_featured: bool | None = None
    featured_position: int | None = None
    bible_reference: str | None = None
    ai_generated: bool | None = None
    category_slugs: list[str] | None = None
    speaker_slugs: list[str] | None = None
    show_slug: str | None = Field(default=None, description="Slug de l'emission ; chaine vide pour detacher")


class CategoryCreate(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9-]+$", max_length=100)
    translations: dict[str, dict[str, str]]
    position: int = 0


class ShowCreate(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9-]+$", max_length=100)
    translations: dict[str, dict[str, str]]
    poster_url: str | None = Field(default=None, max_length=500)
    position: int = 0


class ShowPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    translations: dict[str, dict[str, str]] | None = None
    poster_url: str | None = Field(default=None, max_length=500)
    position: int | None = None
    is_active: bool | None = None


class SyncResult(BaseModel):
    fetched: int
    created: int
    updated: int
    skipped: int
