from app.i18n import localize_category, localize_content, localize_show
from app.models import Content
from app.schemas import AdminContentOut, CategoryOut, ContentOut, ShowRef, SpeakerOut


def to_out(c: Content, lang: str, admin: bool = False) -> ContentOut:
    title, desc, served = localize_content(c, lang)
    data = dict(
        id=c.id, slug=c.slug, youtube_video_id=c.youtube_video_id, content_type=c.content_type,
        title=title, description=desc, thumbnail_url=c.thumbnail_url,
        original_language=c.original_language, language=served,
        available_translations=sorted((c.translations or {}).keys()),
        subtitle_languages=c.subtitle_languages or [], published_at=c.published_at,
        duration_seconds=c.duration_seconds, bible_reference=c.bible_reference,
        ai_generated=c.ai_generated,
        show=ShowRef(slug=c.show.slug, name=localize_show(c.show, lang)[0]) if c.show else None,
        categories=[CategoryOut(slug=x.slug, name=localize_category(x, lang)) for x in c.categories],
        speakers=[SpeakerOut(slug=s.slug, name=s.name) for s in c.speakers],
    )
    if admin:
        return AdminContentOut(**data, status=c.status, is_featured=c.is_featured,
                               featured_position=c.featured_position)
    return ContentOut(**data)
