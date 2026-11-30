"""Client YouTube Data API v3 - cote serveur uniquement. La cle ne quitte jamais le backend."""
import re
from dataclasses import dataclass
from datetime import datetime

import httpx

API = "https://www.googleapis.com/youtube/v3"


class YouTubeError(Exception):
    pass


@dataclass
class VideoInfo:
    video_id: str
    title: str
    description: str
    thumbnail_url: str | None
    published_at: datetime | None
    duration_seconds: int | None
    default_language: str | None


def parse_duration(iso: str | None) -> int | None:
    if not iso:
        return None
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso)
    if not m:
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


class YouTubeClient:
    def __init__(self, api_key: str, client: httpx.Client | None = None):
        if not api_key:
            raise YouTubeError("YOUTUBE_API_KEY non configuree")
        self.key = api_key
        self.http = client or httpx.Client(timeout=15)

    def _get(self, path: str, **params) -> dict:
        r = self.http.get(f"{API}/{path}", params={**params, "key": self.key})
        if r.status_code == 403:
            raise YouTubeError("Acces refuse ou quota YouTube depasse")
        if r.status_code >= 400:
            raise YouTubeError(f"Erreur YouTube {r.status_code}")
        return r.json()

    def uploads_playlist(self, channel_id: str) -> str:
        data = self._get("channels", part="contentDetails", id=channel_id)
        items = data.get("items") or []
        if not items:
            raise YouTubeError("Chaine introuvable")
        return items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

    def list_video_ids(self, playlist_id: str, max_items: int = 200) -> list[str]:
        ids: list[str] = []
        token = None
        while len(ids) < max_items:
            params = dict(part="contentDetails", playlistId=playlist_id, maxResults=50)
            if token:
                params["pageToken"] = token
            data = self._get("playlistItems", **params)
            ids += [i["contentDetails"]["videoId"] for i in data.get("items", [])]
            token = data.get("nextPageToken")
            if not token:
                break
        return ids[:max_items]

    def video_details(self, ids: list[str]) -> list[VideoInfo]:
        out: list[VideoInfo] = []
        for i in range(0, len(ids), 50):
            data = self._get("videos", part="snippet,contentDetails,status", id=",".join(ids[i:i + 50]))
            for it in data.get("items", []):
                st = it.get("status", {})
                # On ignore les videos privees ou non integrables
                if st.get("privacyStatus") not in ("public", "unlisted") or st.get("embeddable") is False:
                    continue
                sn = it["snippet"]
                th = sn.get("thumbnails", {})
                thumb = (th.get("maxres") or th.get("high") or th.get("medium") or th.get("default") or {}).get("url")
                pub = sn.get("publishedAt")
                out.append(VideoInfo(
                    video_id=it["id"], title=sn.get("title", ""), description=sn.get("description", ""),
                    thumbnail_url=thumb,
                    published_at=datetime.fromisoformat(pub.replace("Z", "+00:00")) if pub else None,
                    duration_seconds=parse_duration(it.get("contentDetails", {}).get("duration")),
                    default_language=(sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "")[:2] or None,
                ))
        return out

    def fetch_channel_videos(self, channel_id: str, max_items: int = 200) -> list[VideoInfo]:
        playlist = self.uploads_playlist(channel_id)
        return self.video_details(self.list_video_ids(playlist, max_items))
