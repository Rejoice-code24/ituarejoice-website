"""Puts the newest long-form YouTube video (never a Short) on the page.

Changes index.html and latest-video.jpg only when there is a new video.
"""
import html
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

CHANNEL = "UCm1NYXlR3H6Nk1NCxOQ7Zyg"  # youtube.com/@ituarejoice
ROOT = Path(__file__).resolve().parent.parent
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def newest(feed):
    videos = []
    for entry in ET.fromstring(feed).findall("a:entry", NS):
        link = entry.find("a:link[@rel='alternate']", NS).get("href")
        if "/watch?v=" in link:  # Shorts use /shorts/
            videos.append((
                entry.findtext("a:published", namespaces=NS),
                entry.findtext("yt:videoId", namespaces=NS),
                entry.findtext("a:title", namespaces=NS),
            ))
    return max(videos) if videos else None


def thumbnail(video):
    # maxres is missing for some videos; the page crops the bars off the smaller ones
    for name in ("maxresdefault", "sddefault", "hqdefault"):
        try:
            image = get(f"https://i.ytimg.com/vi/{video}/{name}.jpg")
        except urllib.error.HTTPError:
            continue
        if image[:2] == b"\xff\xd8" and len(image) > 5000:
            return image
    raise SystemExit(f"No thumbnail found for {video}")


def main():
    found = newest(get(f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL}"))
    if not found:
        print("No long-form video among the last 15 uploads, nothing changed")
        return
    _, video, title = found
    if not re.fullmatch(r"[\w-]{11}", video):
        raise SystemExit("Unexpected video id")
    page = ROOT / "index.html"
    text = page.read_text(encoding="utf-8")
    if f"watch?v={video}" in text:
        print("Already showing the newest video")
        return
    text, links = re.subn(
        r'(id="video" href=")[^"]*', lambda m: f"{m[1]}https://www.youtube.com/watch?v={video}", text)
    text, images = re.subn(
        r'(<img src="latest-video\.jpg[^"]*" alt=")[^"]*', lambda m: m[1] + html.escape(title), text)
    if (links, images) != (1, 1):
        raise SystemExit("Could not find the video card in index.html")
    # the video id in the address stops browsers showing the old saved picture
    text = re.sub(r'src="latest-video\.jpg[^"]*"', f'src="latest-video.jpg?v={video}"', text)
    image = thumbnail(video)
    (ROOT / "latest-video.jpg").write_bytes(image)
    page.write_text(text, encoding="utf-8")
    print(f"Now showing {video}")


if __name__ == "__main__":
    main()
