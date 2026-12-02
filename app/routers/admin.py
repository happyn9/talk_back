from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.deps import require_admin
from app.models import CONTENT_TYPES, STATUSES, Category, Content, Show, Speaker
from app.schemas import AdminContentOut, CategoryCreate, ContentPatch, ShowCreate, ShowPatch, SyncResult
from app.serializers import to_out
from app.services.sync import sync_videos
from app.services.youtube import YouTubeClient, YouTubeError

router = APIRouter(prefix="/api/v1/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def get_youtube() -> YouTubeClient:
    s = get_settings()
    try:
        return YouTubeClient(s.youtube_api_key)
    except YouTubeError as e:
        raise HTTPException(503, str(e))


@router.post("/youtube/sync", response_model=SyncResult)
def youtube_sync(max_items: int = 200, db: Session = Depends(get_db), yt: YouTubeClient = Depends(get_youtube)) -> SyncResult:
    channel = get_settings().youtube_channel_id
    if not channel:
        raise HTTPException(503, "YOUTUBE_CHANNEL_ID non configure")
    try:
        ids = yt.list_video_ids(yt.uploads_playlist(channel), max_items)
        videos = yt.video_details(ids)
    except YouTubeError as e:
        raise HTTPException(502, str(e))
    return sync_videos(db, videos, fetched_total=len(ids))


@router.get("/contents", response_model=list[AdminContentOut])
def admin_list(status: str | None = None, lang: str = "fr", limit: int = 50, offset: int = 0, db: Session = Depends(get_db)):
    stmt = select(Content)
    if status:
        stmt = stmt.where(Content.status == status)
    rows = db.scalars(stmt.order_by(Content.created_at.desc()).limit(min(limit, 200)).offset(offset)).all()
    return [to_out(c, lang, admin=True) for c in rows]


@router.patch("/contents/{content_id}", response_model=AdminContentOut)
def admin_patch(content_id: int, body: ContentPatch, db: Session = Depends(get_db)):
    c = db.get(Content, content_id)
    if not c:
        raise HTTPException(404, "Contenu introuvable")
    data = body.model_dump(exclude_unset=True)
    if "content_type" in data and data["content_type"] not in CONTENT_TYPES:
        raise HTTPException(422, f"content_type invalide: {CONTENT_TYPES}")
    if "status" in data and data["status"] not in STATUSES:
        raise HTTPException(422, f"status invalide: {STATUSES}")
    cat_slugs = data.pop("category_slugs", None)
    spk_slugs = data.pop("speaker_slugs", None)
    show_slug = data.pop("show_slug", None) if "show_slug" in data else ...
    for k, v in data.items():
        setattr(c, k, v)
    if cat_slugs is not None:
        c.categories = list(db.scalars(select(Category).where(Category.slug.in_(cat_slugs))))
    if spk_slugs is not None:
        c.speakers = list(db.scalars(select(Speaker).where(Speaker.slug.in_(spk_slugs))))
    if show_slug is not ...:
        if show_slug in (None, ""):
            c.show = None
        else:
            sh = db.scalar(select(Show).where(Show.slug == show_slug))
            if not sh:
                raise HTTPException(422, f"Emission inconnue: {show_slug}")
            c.show = sh
    db.commit()
    return to_out(c, "fr", admin=True)


@router.post("/categories", status_code=201)
def create_category(body: CategoryCreate, db: Session = Depends(get_db)):
    if db.scalar(select(Category.id).where(Category.slug == body.slug)):
        raise HTTPException(409, "Slug deja utilise")
    cat = Category(slug=body.slug, translations=body.translations, position=body.position)
    db.add(cat)
    db.commit()
    return {"id": cat.id, "slug": cat.slug}


@router.post("/shows", status_code=201)
def create_show(body: ShowCreate, db: Session = Depends(get_db)):
    if db.scalar(select(Show.id).where(Show.slug == body.slug)):
        raise HTTPException(409, "Slug deja utilise")
    sh = Show(slug=body.slug, translations=body.translations, poster_url=body.poster_url, position=body.position)
    db.add(sh)
    db.commit()
    return {"id": sh.id, "slug": sh.slug}


@router.patch("/shows/{slug}")
def patch_show(slug: str, body: ShowPatch, db: Session = Depends(get_db)):
    sh = db.scalar(select(Show).where(Show.slug == slug))
    if not sh:
        raise HTTPException(404, "Emission introuvable")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(sh, k, v)
    db.commit()
    return {"id": sh.id, "slug": sh.slug, "is_active": sh.is_active}
