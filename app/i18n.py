from app.config import get_settings
from app.models import Category, Content, Show


def resolve_lang(lang: str | None) -> str:
    s = get_settings()
    return lang if lang in s.supported_languages else s.default_language


def localize_content(c: Content, lang: str) -> tuple[str, str, str]:
    """Titre/description dans `lang` si une traduction existe, sinon langue originale."""
    if lang != c.original_language:
        t = (c.translations or {}).get(lang) or {}
        if t.get("title"):
            return t["title"], t.get("description") or c.description, lang
    return c.title, c.description, c.original_language


def localize_category(cat: Category, lang: str) -> str:
    tr = cat.translations or {}
    default = get_settings().default_language
    for code in (lang, default, "en"):
        if tr.get(code, {}).get("name"):
            return tr[code]["name"]
    return cat.slug


def localize_show(sh: Show, lang: str) -> tuple[str, str]:
    """(nom, description) dans `lang`, avec repli sur la langue par defaut puis l'anglais."""
    tr = sh.translations or {}
    default = get_settings().default_language
    for code in (lang, default, "en"):
        if tr.get(code, {}).get("name"):
            return tr[code]["name"], tr[code].get("description", "")
    return sh.slug, ""
