# talk_back — backend temporaire Talk The Talk

Backend de travail **isole** (Addendum V1.2) : FastAPI + PostgreSQL (Supabase) + Docker.
Il ne touche ni a l'ancien backend ni a la base de production du mobile.

## Lancer en local
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # puis remplir
alembic upgrade head
uvicorn app.main:app --reload   # docs: http://localhost:8000/docs
pytest
```

## API v1
Public : `GET /api/v1/contents` (filtres `type, category, speaker, q, lang, sort, limit, offset`),
`/contents/{slug}`, `/hero`, `/categories`. Seuls les contenus `published` sont visibles.
Admin (header `X-Admin-Key`, **temporaire**) : `POST /api/v1/admin/youtube/sync`,
`GET/PATCH /api/v1/admin/contents`, `POST /api/v1/admin/categories`.

## Principes
- La cle YouTube n'existe que cote serveur. La synchro cree des **brouillons** ; publier = decision editoriale.
- `youtube_video_id` est distinct de l'`id` interne.
- Langues `fr/en/sw` ; sans traduction, on sert la langue originale et `language` l'indique.

## Supabase + Render
`DATABASE_URL` : utiliser la chaine **Session pooler** de Supabase (l'hote direct est IPv6 uniquement,
Render ne peut pas s'y connecter). Le Dockerfile applique `alembic upgrade head` au demarrage.

## Hors perimetre (lots suivants)
Collections, comptes/roles reels, favoris, podcasts audio hebergés, planification de la synchro.
# talk_front
