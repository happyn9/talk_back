import re
import unicodedata

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Content
from app.schemas import SyncResult
from app.services.youtube import VideoInfo


def slugify(text: str) -> str:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return (t or "video")[:150]


def unique_slug(db: Session, base: str, suffix: str) -> str:
    slug = base
    if db.scalar(select(Content.id).where(Content.slug == slug)):
        slug = f"{base}-{suffix.lower()}"
    return slug


def sync_videos(db: Session, videos: list[VideoInfo], fetched_total: int | None = None) -> SyncResult:
    """Importe les videos en BROUILLON. Un contenu existant n'est jamais depublie ni reclasse :
    seuls les champs techniques (miniature, duree) sont rafraichis."""
    default_lang = get_settings().default_language
    created = updated = 0
    existing = {c.youtube_video_id: c for c in db.scalars(
        select(Content).where(Content.youtube_video_id.in_([v.video_id for v in videos])))}
    for v in videos:
        c = existing.get(v.video_id)
        if c:
            c.thumbnail_url = v.thumbnail_url or c.thumbnail_url
            c.duration_seconds = v.duration_seconds or c.duration_seconds
            updated += 1
        else:
            db.add(Content(
                youtube_video_id=v.video_id, slug=unique_slug(db, slugify(v.title), v.video_id),
                title=v.title, description=v.description, thumbnail_url=v.thumbnail_url,
                published_at=v.published_at, duration_seconds=v.duration_seconds,
                original_language=v.default_language if v.default_language in ("fr", "en", "sw") else default_lang,
                status="draft",
            ))
            db.flush()
            created += 1
    db.commit()
    total = fetched_total if fetched_total is not None else len(videos)
    return SyncResult(fetched=total, created=created, updated=updated, skipped=total - len(videos))
