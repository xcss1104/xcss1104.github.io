"""Refresh published metadata from the two configured public YouTube playlists only."""
import datetime as dt
import json
import html
from zoneinfo import ZoneInfo
import pathlib
import re
import urllib.request
import xml.etree.ElementTree as ET

PLAYLIST = "PLe1nB2DnOWaA"
CHANNEL = "UCFEFobtI2INA5jI9NqNM5wA"
FEED = "https://www.youtube.com/feeds/videos.xml?playlist_id=" + PLAYLIST
N = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
PATH = pathlib.Path("episodes.json")


def merge(xml, archive, playlist=PLAYLIST):
    root = ET.fromstring(xml)
    if root.findtext("yt:playlistId", namespaces=N) != playlist or root.findtext("yt:channelId", namespaces=N) != CHANNEL:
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




PEOPLE_PLAYLIST = "PLJGXjXPGfEYQ"
PEOPLE_PAGE = pathlib.Path("index.html")
PEOPLE_SECTION = re.compile(r'<section class="kyoto-feature" id="people-beyond-court"[^>]*>.*?</section>', re.S)
PEOPLE_DATA = re.compile(r'<script type="application/json" id="people-archive-data">(.*?)</script>', re.S)
PEOPLE_SEED = {"episodes": [{
    "id": "yt:8tsX5nJq9pQ", "youtube_id": "8tsX5nJq9pQ",
    "title_zh": "在勇士主场，我遇到了一位特别的摄影师｜格伦的那袋照片｜People Beyond the Court EP.01",
    "title_en": "A special photographer at a Warriors home game | Glenn’s bag of photographs | People Beyond the Court EP.01",
    "published_at": "2026-12-31", "duration": "3:13", "source": "youtube", "bili_id": None,
}]}


def people_date(episode):
    value = episode.get("published_at") or ""
    try:
        date = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        if date.tzinfo is not None:
            date = date.astimezone(ZoneInfo("America/Los_Angeles"))
        zh = f"{date.year} 年 {date.month} 月 {date.day} 日"
        en = f"{date:%B} {date.day}, {date.year}"
        return zh, en
    except ValueError:
        return "", ""


def people_title(episode):
    zh = episode["title_zh"]
    return html.escape(zh), html.escape(episode.get("title_en") or zh)


def people_video(episode):
    video = episode.get("youtube_id", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video):
        raise ValueError("Invalid video id in People archive")
    return video


def people_markup(archive):
    episodes = archive["episodes"]
    latest = episodes[0]
    vid = people_video(latest)
    zh, en = people_title(latest)
    date_zh, date_en = people_date(latest)
    duration = latest.get("duration")
    if duration:
        date_zh = html.escape(str(duration)) + " · " + date_zh
        date_en = html.escape(str(duration)) + " · " + date_en
    past = []
    for episode in episodes[1:]:
        old_zh, old_en = people_title(episode)
        old_vid = people_video(episode)
        dz, de = people_date(episode)
        past.append(f'<li><a href="https://www.youtube.com/watch?v={old_vid}" target="_blank" rel="noopener noreferrer" data-zh="{old_zh}" data-en="{old_en}">{old_zh}</a> <span data-zh="{dz}" data-en="{de}">{dz}</span></li>')
    previous = ''
    if past:
        previous = '<h3 data-zh="往期作品" data-en="Previous films">往期作品</h3>\n        <ul>' + '\n          '.join(past) + '</ul>'
    # Escape HTML-significant characters even inside the inert JSON script element.
    data = json.dumps(archive, ensure_ascii=False, sort_keys=True).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return f'''<section class="kyoto-feature" id="people-beyond-court" aria-labelledby="people-title">
    <div class="kyoto-feature-inner">
      <a href="https://www.youtube.com/watch?v={vid}" class="kyoto-feature-image" target="_blank" rel="noopener noreferrer" aria-label="Watch the latest People Beyond the Court film">
        <div class="kyoto-image"><span class="kyoto-image-fallback" aria-hidden="true">PEOPLE BEYOND THE COURT</span><img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" alt="{zh}" width="480" height="360" loading="lazy" referrerpolicy="no-referrer" data-fallback-image></div>
        <span class="kyoto-image-credit" data-zh="{date_zh}" data-en="{date_en}">{date_zh}</span>
      </a>
      <div class="kyoto-feature-copy">
        <p class="kicker" data-zh="系列 · 最新作品" data-en="SERIES · LATEST FILM">系列 · 最新作品</p>
        <h2 id="people-title" data-zh="球场之外的人" data-en="People Beyond the Court">球场之外的人</h2>
        <p class="kyoto-subtitle" data-zh="People Beyond the Court" data-en="球场之外的人">People Beyond the Court</p>
        <p data-zh="{zh}" data-en="{en}">{zh}</p>
        <p data-zh="走近球场里那些比分之外、镜头之外的人。" data-en="Stories of the people beyond the scoreboard and the broadcast cameras.">走近球场里那些比分之外、镜头之外的人。</p>
        <div class="feature-actions">
          <a class="button kyoto-button" href="https://www.youtube.com/watch?v={vid}" target="_blank" rel="noopener noreferrer" data-zh="观看最新一集" data-en="Watch the latest film">观看最新一集</a>
          <a class="button kyoto-outline" href="https://www.youtube.com/playlist?list={PEOPLE_PLAYLIST}" target="_blank" rel="noopener noreferrer" data-zh="浏览完整合集" data-en="View the full playlist">浏览完整合集</a>
        </div>
        {previous}
      </div>
    </div>
    <script type="application/json" id="people-archive-data">{data}</script>
  </section>'''


def sync_people():
    try:
        page = PEOPLE_PAGE.read_text(encoding="utf-8")
        matches = list(PEOPLE_SECTION.finditer(page))
        if len(matches) != 1:
            raise ValueError("Expected exactly one People Beyond the Court section")
        section = matches[0]
        stored = PEOPLE_DATA.search(section.group())
        archive = json.loads(stored.group(1)) if stored else PEOPLE_SEED
        request = urllib.request.Request(
            "https://www.youtube.com/feeds/videos.xml?playlist_id=" + PEOPLE_PLAYLIST,
            headers={"Accept": "application/atom+xml", "User-Agent": "CourtsideBeyondArchive/1.0"},
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            xml = response.read(1_000_001)
        if len(xml) > 1_000_000:
            raise ValueError("Feed too large")
        updated = merge(xml, archive, playlist=PEOPLE_PLAYLIST)
        rendered = people_markup(updated)
        new_page = page[:section.start()] + rendered + page[section.end():]
        if new_page != page:
            temporary = PEOPLE_PAGE.with_suffix(".tmp")
            temporary.write_text(new_page, encoding="utf-8")
            temporary.replace(PEOPLE_PAGE)
        print("Verified People Beyond the Court archive:", len(updated["episodes"]), "episodes")
    except Exception as error:
        print("::warning::People Beyond the Court refresh unavailable; retaining previous verified archive:", type(error).__name__, str(error)[:100])


if __name__ == "__main__":
    main()
    sync_people()
