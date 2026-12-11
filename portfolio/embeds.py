"""Turn ordinary video share links into URLs that can be shown in an <iframe>."""

import re
from urllib.parse import parse_qs, urlparse

_YT_ID = r"[A-Za-z0-9_-]{11}"


def to_embed_url(url):
    if not url:
        return ""
    parsed = urlparse(url.strip())
    host = (parsed.netloc or "").lower().removeprefix("www.").removeprefix("m.")
    path = parsed.path

    # YouTube: watch?v=ID, youtu.be/ID, /shorts/ID, /embed/ID, /live/ID
    if host in {"youtube.com", "youtube-nocookie.com", "music.youtube.com"}:
        video_id = parse_qs(parsed.query).get("v", [""])[0]
        if not video_id:
            m = re.match(rf"^/(?:shorts|embed|live|v)/({_YT_ID})", path)
            video_id = m.group(1) if m else ""
        if re.fullmatch(_YT_ID, video_id or ""):
            return f"https://www.youtube-nocookie.com/embed/{video_id}"
    if host == "youtu.be":
        m = re.match(rf"^/({_YT_ID})", path)
        if m:
            return f"https://www.youtube-nocookie.com/embed/{m.group(1)}"

    # Vimeo: vimeo.com/123456 (optionally /hash for unlisted videos)
    if host == "vimeo.com":
        m = re.match(r"^/(\d+)(?:/([0-9a-f]+))?", path)
        if m:
            embed = f"https://player.vimeo.com/video/{m.group(1)}"
            return embed + (f"?h={m.group(2)}" if m.group(2) else "")
    if host == "player.vimeo.com":
        return url

    # Loom: loom.com/share/ID -> loom.com/embed/ID
    if host == "loom.com":
        m = re.match(r"^/(?:share|embed)/([0-9a-f]+)", path)
        if m:
            return f"https://www.loom.com/embed/{m.group(1)}"

    # Google Drive: /file/d/ID/view -> /file/d/ID/preview
    if host == "drive.google.com":
        m = re.match(r"^/file/d/([^/]+)", path)
        if m:
            return f"https://drive.google.com/file/d/{m.group(1)}/preview"
        file_id = parse_qs(parsed.query).get("id", [""])[0]
        if file_id:
            return f"https://drive.google.com/file/d/{file_id}/preview"

    # Unknown provider: try the link as-is.
    return url
