import secrets

from fastapi import Header, HTTPException

from app.config import get_settings


def require_admin(x_admin_key: str | None = Header(default=None)) -> None:
    """Protection TEMPORAIRE par cle d'API serveur. A remplacer par des comptes et roles
    (super admin / editeur / validateur) apres l'audit du backend historique."""
    expected = get_settings().admin_api_key
    if not expected or not x_admin_key or not secrets.compare_digest(x_admin_key, expected):
        raise HTTPException(status_code=401, detail="Non autorise")
