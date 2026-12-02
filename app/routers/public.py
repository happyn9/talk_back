from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import or_, select, func
from sqlalchemy.orm import Session

from app.db import get_db
from app.i18n import localize_category, localize_show, resolve_lang
from app.models import Category, Content, Show, Speaker
from app.schemas import CategoryOut, ContentOut, Page, ShowOut
from app.serializers import to_out

router = APIRouter(prefix="/api/v1", tags=["public"])
CACHE = "public, max-age=60, stale-while-revalidate=300"


def _published():
    return Content.status == "published"


@router.get("/contents", response_model=Page)
def list_contents(
    response: Response,
    db: Session = Depends(get_db),
    lang: str | None = None,
    type: str | None = None,
    category: str | None = None,
    speaker: str | None = None,
    show: str | None = None,
    q: str | None = Query(default=None, max_length=100),
    sort: str = Query(default="recent", pattern="^(recent|oldest|featured)$"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> Page:
    lang = resolve_lang(lang)
    stmt = select(Content).where(_published())
    if type:
        stmt = stmt.where(Content.content_type == type)
    if category:
        stmt = stmt.where(Content.categories.any(Category.slug == category))
    if speaker:
        stmt = stmt.where(Content.speakers.any(Speaker.slug == speaker))
    if show:
        stmt = stmt.where(Content.show.has(Show.slug == show))
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(func.lower(Content.title).like(like), func.lower(Content.description).like(like)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    order = {
        "recent": [Content.published_at.desc()],
        "oldest": [Content.published_at.asc()],
        "featured": [Content.is_featured.desc(), Content.published_at.desc()],
    }[sort]
    rows = db.scalars(stmt.order_by(*order, Content.id.desc()).limit(limit).offset(offset)).all()
    response.headers["Cache-Control"] = CACHE
    return Page(items=[to_out(c, lang) for c in rows], total=total, limit=limit, offset=offset)


@router.get("/contents/{slug}", response_model=ContentOut)
def get_content(slug: str, response: Response, lang: str | None = None, db: Session = Depends(get_db)) -> ContentOut:
    c = db.scalar(select(Content).where(Content.slug == slug, _published()))
    if not c:
        raise HTTPException(404, "Contenu introuvable")
    response.headers["Cache-Control"] = CACHE
    return to_out(c, resolve_lang(lang))


@router.get("/hero", response_model=list[ContentOut])
def hero(response: Response, lang: str | None = None, db: Session = Depends(get_db)) -> list[ContentOut]:
    rows = db.scalars(
        select(Content).where(_published(), Content.is_featured.is_(True))
        .order_by(Content.featured_position.asc().nulls_last(), Content.published_at.desc()).limit(5)
    ).all()
    response.headers["Cache-Control"] = CACHE
    return [to_out(c, resolve_lang(lang)) for c in rows]


@router.get("/categories", response_model=list[CategoryOut])
def categories(response: Response, lang: str | None = None, db: Session = Depends(get_db)) -> list[CategoryOut]:
    lang = resolve_lang(lang)
    rows = db.scalars(select(Category).order_by(Category.position, Category.slug)).all()
    response.headers["Cache-Control"] = CACHE
    return [CategoryOut(slug=c.slug, name=localize_category(c, lang)) for c in rows]


def _show_out(db: Session, sh: Show, lang: str) -> ShowOut:
    name, description = localize_show(sh, lang)
    count = db.scalar(select(func.count()).select_from(Content).where(Content.show_id == sh.id, _published())) or 0
    return ShowOut(slug=sh.slug, name=name, description=description, poster_url=sh.poster_url, video_count=count)


@router.get("/shows", response_model=list[ShowOut])
def shows(response: Response, lang: str | None = None, db: Session = Depends(get_db)) -> list[ShowOut]:
    lang = resolve_lang(lang)
    rows = db.scalars(select(Show).where(Show.is_active.is_(True)).order_by(Show.position, Show.slug)).all()
    response.headers["Cache-Control"] = CACHE
    return [_show_out(db, sh, lang) for sh in rows]


@router.get("/shows/{slug}", response_model=ShowOut)
def show_detail(slug: str, response: Response, lang: str | None = None, db: Session = Depends(get_db)) -> ShowOut:
    sh = db.scalar(select(Show).where(Show.slug == slug, Show.is_active.is_(True)))
    if not sh:
        raise HTTPException(404, "Emission introuvable")
    response.headers["Cache-Control"] = CACHE
    return _show_out(db, sh, resolve_lang(lang))
