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

## Emissions (shows)
Une emission regroupe des contenus (ce n'est pas une chaine TV : ni direct, ni grille). Public : `GET /api/v1/shows`,
`/shows/{slug}`, et le filtre `?show=slug` sur `/contents`. Admin : `POST/PATCH /api/v1/admin/shows`,
et `show_slug` dans `PATCH /admin/contents/{id}`. L'affiche (`poster_url`) est optionnelle : sans elle, le site
genere une affiche typographique.

Creer les trois emissions de depart (remplacer l'URL et la cle admin ; les descriptions restent a rediger) :
```bash
API=https://VOTRE-API.onrender.com ; KEY=VOTRE_CLE_ADMIN
for s in "come-close-to-god|Come Close to God" "do-it-anyway|Do It Anyway" "bridging-the-gap|Bridging the Gap"; do
  slug=${s%%|*}; name=${s##*|}
  curl -s -X POST "$API/api/v1/admin/shows" -H "X-Admin-Key: $KEY" -H "Content-Type: application/json" \
    -d "{\"slug\":\"$slug\",\"translations\":{\"fr\":{\"name\":\"$name\"},\"en\":{\"name\":\"$name\"},\"sw\":{\"name\":\"$name\"}}}"
done
```

## Principes
- La cle YouTube n'existe que cote serveur. La synchro cree des **brouillons** ; publier = decision editoriale.
- `youtube_video_id` est distinct de l'`id` interne.
- Langues `fr/en/sw` ; sans traduction, on sert la langue originale et `language` l'indique.

## Supabase + Render
`DATABASE_URL` : utiliser la chaine **Session pooler** de Supabase (l'hote direct est IPv6 uniquement,
Render ne peut pas s'y connecter). Le Dockerfile applique `alembic upgrade head` au demarrage.

## Hors perimetre (lots suivants)
Collections, comptes/roles reels, favoris, podcasts audio hebergés, planification de la synchro.
