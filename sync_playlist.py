"""Refresh published metadata from the fixed public YouTube playlist only."""
import datetime as dt
import json
import pathlib
import re
import urllib.request
import xml.etree.ElementTree as ET

PLAYLIST = "PLe1nB2DnOWaA"
CHANNEL = "UCFEFobtI2INA5jI9NqNM5wA"
FEED = "https://www.youtube.com/feeds/videos.xml?playlist_id=" + PLAYLIST
N = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
PATH = pathlib.Path("episodes.json")


def merge(xml, archive):
    root = ET.fromstring(xml)
    if root.findtext("yt:playlistId", namespaces=N) != PLAYLIST or root.findtext("yt:channelId", namespaces=N) != CHANNEL:
        raise ValueError("Unexpected playlist identity")
    known = {str(e["id"]): dict(e) for e in archive["episodes"]}
    seen = set()
    for item in root.findall("a:entry", N):
        video = item.findtext("yt:videoId", namespaces=N) or ""
        channel = item.findtext("yt:channelId", namespaces=N)
        title = (item.findtext("a:title", namespaces=N) or "").strip()
        published = item.findtext("a:published", namespaces=N) or ""
        if channel != CHANNEL or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video) or not title or len(title) > 300 or video in seen:
            continue
        try:
            date = dt.datetime.fromisoformat(published.replace("Z", "+00:00"))
            if date.tzinfo is None:
                continue
            published = date.astimezone(dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        except ValueError:
            continue
        seen.add(video)
        key = "yt:" + video
        existing = known.get(key, {})
        old_zh = existing.get("title_zh")
        old_en = existing.get("title_en")
        known[key] = {
            "id": key, "title_zh": title,
            "title_en": old_en if old_en and old_en != old_zh else title,
            "youtube_id": video, "bili_id": existing.get("bili_id"),
            "published_at": published, "duration": existing.get("duration"),
            "source": existing.get("source", "youtube"),
        }
    if not seen:
        raise ValueError("No verified videos in playlist")
    return {"episodes": sorted(known.values(), key=lambda e: (e.get("published_at") or "", e["id"]), reverse=True)}


def main():
    archive = json.loads(PATH.read_text(encoding="utf-8"))
    try:
        request = urllib.request.Request(FEED, headers={"Accept": "application/atom+xml", "User-Agent": "CourtsideBeyondArchive/1.0"})
        with urllib.request.urlopen(request, timeout=20) as response:
            xml = response.read(1_000_001)
        if len(xml) > 1_000_000:
            raise ValueError("Feed too large")
        updated = merge(xml, archive)
        if updated != archive:
            path = PATH.with_suffix(".tmp")
            path.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            path.replace(PATH)
        print("Verified archive:", len(updated["episodes"]), "episodes")
    except Exception as error:
        print("::warning::Playlist refresh unavailable; retaining previous verified archive:", type(error).__name__, str(error)[:100])


if __name__ == "__main__":
    main()
