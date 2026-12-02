import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["ADMIN_API_KEY"] = "test-key"
os.environ["YOUTUBE_API_KEY"] = "yt"
os.environ["YOUTUBE_CHANNEL_ID"] = "UCx"

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.routers.admin import get_youtube
from app.services.youtube import YouTubeClient, parse_duration

H = {"X-Admin-Key": "test-key"}


def fake_youtube_handler(request: httpx.Request) -> httpx.Response:
    p = request.url.path
    if p.endswith("/channels"):
        return httpx.Response(200, json={"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]})
    if p.endswith("/playlistItems"):
        return httpx.Response(200, json={"items": [{"contentDetails": {"videoId": v}} for v in ("a1", "b2", "c3")]})
    if p.endswith("/videos"):
        def item(i, title, privacy="public"):
            return {"id": i, "status": {"privacyStatus": privacy, "embeddable": True},
                    "snippet": {"title": title, "description": "d", "publishedAt": "2026-11-01T10:00:00Z",
                                "thumbnails": {"high": {"url": f"https://img/{i}.jpg"}}},
                    "contentDetails": {"duration": "PT1H2M3S"}}
        return httpx.Response(200, json={"items": [item("a1", "Foi et Espérance"), item("b2", "Teaching One"), item("c3", "Secret", "private")]})
    return httpx.Response(404)


@pytest.fixture()
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)

    def override_db():
        with Session() as s:
            yield s

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_youtube] = lambda: YouTubeClient("yt", httpx.Client(transport=httpx.MockTransport(fake_youtube_handler)))
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_parse_duration():
    assert parse_duration("PT1H2M3S") == 3723
    assert parse_duration("PT45S") == 45


def test_admin_requires_key(client):
    assert client.post("/api/v1/admin/youtube/sync").status_code == 401
    assert client.post("/api/v1/admin/youtube/sync", headers={"X-Admin-Key": "bad"}).status_code == 401


def test_sync_creates_drafts_and_skips_private(client):
    r = client.post("/api/v1/admin/youtube/sync", headers=H)
    assert r.json() == {"fetched": 3, "created": 2, "updated": 0, "skipped": 1}
    # idempotent
    assert client.post("/api/v1/admin/youtube/sync", headers=H).json()["created"] == 0
    # brouillons invisibles du public
    assert client.get("/api/v1/contents").json()["total"] == 0


def test_publish_filter_and_translation(client):
    client.post("/api/v1/admin/youtube/sync", headers=H)
    client.post("/api/v1/admin/categories", headers=H, json={
        "slug": "predications", "translations": {"fr": {"name": "Prédications"}, "en": {"name": "Preachings"}}})
    items = client.get("/api/v1/admin/contents", headers=H).json()
    cid = next(i["id"] for i in items if i["youtube_video_id"] == "a1")
    r = client.patch(f"/api/v1/admin/contents/{cid}", headers=H, json={
        "status": "published", "content_type": "preaching", "category_slugs": ["predications"],
        "is_featured": True, "translations": {"en": {"title": "Faith and Hope"}}})
    assert r.status_code == 200

    page = client.get("/api/v1/contents", params={"lang": "en", "category": "predications"}).json()
    assert page["total"] == 1
    item = page["items"][0]
    assert item["title"] == "Faith and Hope" and item["language"] == "en"
    assert item["categories"][0]["name"] == "Preachings"
    # langue sans traduction -> retombe sur l'originale
    sw = client.get("/api/v1/contents", params={"lang": "sw"}).json()["items"][0]
    assert sw["title"] == "Foi et Espérance" and sw["language"] == "fr"
    assert client.get("/api/v1/hero").json()[0]["slug"] == item["slug"]
    assert client.get(f"/api/v1/contents/{item['slug']}").status_code == 200
    assert client.get("/api/v1/contents", params={"q": "teaching"}).json()["total"] == 0  # non publie


def test_invalid_status_rejected(client):
    client.post("/api/v1/admin/youtube/sync", headers=H)
    assert client.patch("/api/v1/admin/contents/1", headers=H, json={"status": "nope"}).status_code == 422


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_shows_flow(client):
    client.post("/api/v1/admin/youtube/sync", headers=H)
    r = client.post("/api/v1/admin/shows", headers=H, json={
        "slug": "do-it-anyway", "translations": {"en": {"name": "Do It Anyway", "description": "Keep going."}, "fr": {"name": "Do It Anyway"}}})
    assert r.status_code == 201
    assert client.post("/api/v1/admin/shows", headers=H, json={"slug": "do-it-anyway", "translations": {}}).status_code == 409
    assert client.post("/api/v1/admin/shows", json={"slug": "x", "translations": {}}).status_code == 401
    items = client.get("/api/v1/admin/contents", headers=H).json()
    cid = items[0]["id"]
    # assigner une emission inconnue -> 422
    assert client.patch(f"/api/v1/admin/contents/{cid}", headers=H, json={"show_slug": "nope"}).status_code == 422
    r = client.patch(f"/api/v1/admin/contents/{cid}", headers=H, json={"status": "published", "show_slug": "do-it-anyway"})
    assert r.status_code == 200 and r.json()["show"]["slug"] == "do-it-anyway"
    # liste publique : compte uniquement les contenus publies
    shows = client.get("/api/v1/shows", params={"lang": "en"}).json()
    assert shows == [{"slug": "do-it-anyway", "name": "Do It Anyway", "description": "Keep going.", "poster_url": None, "video_count": 1}]
    assert client.get("/api/v1/shows/do-it-anyway", params={"lang": "sw"}).json()["name"] == "Do It Anyway"  # repli
    assert client.get("/api/v1/shows/nope").status_code == 404
    page = client.get("/api/v1/contents", params={"show": "do-it-anyway"}).json()
    assert page["total"] == 1 and page["items"][0]["show"]["name"] == "Do It Anyway"
    assert client.get("/api/v1/contents", params={"show": "autre"}).json()["total"] == 0
    # desactiver : disparait de la liste publique
    client.patch("/api/v1/admin/shows/do-it-anyway", headers=H, json={"is_active": False})
    assert client.get("/api/v1/shows").json() == []
    # detacher
    client.patch(f"/api/v1/admin/contents/{cid}", headers=H, json={"show_slug": ""})
    assert client.get("/api/v1/contents", params={"show": "do-it-anyway"}).json()["total"] == 0
