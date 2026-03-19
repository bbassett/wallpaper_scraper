import os
import re
import time

import requests
from PIL import Image

SUBREDDIT_URL = "https://www.reddit.com/r/wallpaper/top.json"
PHOTOS_DIR = "./photos"
MIN_WIDTH = 3840
MIN_HEIGHT = 2160
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")
DELAY_BETWEEN_PAGES = 1
HEADERS = {"User-Agent": "wallpaper-scraper/1.0"}


def sanitize_filename(title, extension):
    name = re.sub(r'[^\w\s-]', '', title).strip()
    name = re.sub(r'\s+', '_', name)
    name = name[:200]
    return f"{name}{extension}"


def get_extension(url):
    path = url.split("?")[0]
    for ext in IMAGE_EXTENSIONS:
        if path.lower().endswith(ext):
            return ext
    return None


def fetch_posts():
    after = None
    page = 0
    while True:
        page += 1
        params = {"t": "year", "limit": 100, "raw_json": 1}
        if after:
            params["after"] = after

        print(f"Fetching page {page}...")
        response = requests.get(SUBREDDIT_URL, headers=HEADERS, params=params)
        response.raise_for_status()
        data = response.json()

        posts = data["data"]["children"]
        if not posts:
            print("No more posts.")
            break

        print(f"  Found {len(posts)} posts")

        for post in posts:
            yield post["data"]

        after = data["data"].get("after")
        if not after:
            break

        print(f"  Waiting {DELAY_BETWEEN_PAGES}s before next page...")
        time.sleep(DELAY_BETWEEN_PAGES)


def download_and_check(url, filepath):
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()

    with open(filepath, "wb") as f:
        f.write(response.content)

    with Image.open(filepath) as img:
        width, height = img.size

    if width < MIN_WIDTH or height < MIN_HEIGHT:
        os.remove(filepath)
        return False, width, height

    return True, width, height


def main():
    os.makedirs(PHOTOS_DIR, exist_ok=True)

    saved = 0
    skipped = 0

    for post in fetch_posts():
        url = post.get("url", "")
        title = post.get("title", "untitled")

        if post.get("over_18", False):
            print(f'  "{title}" — NSFW, skipping')
            skipped += 1
            continue

        ext = get_extension(url)
        if not ext:
            print(f'  "{title}" — not a direct image link, skipping')
            continue

        filename = sanitize_filename(title, ext)
        filepath = os.path.join(PHOTOS_DIR, filename)

        if os.path.exists(filepath):
            print(f'  "{title}" — already exists, skipping')
            skipped += 1
            continue

        print(f'  "{title}" — downloading...')
        try:
            kept, w, h = download_and_check(url, filepath)
            if kept:
                print(f"    ✓ saved ({w}x{h})")
                saved += 1
            else:
                print(f"    ✗ too small ({w}x{h}), discarded")
                skipped += 1
        except Exception as e:
            print(f"    ✗ error: {e}")
            if os.path.exists(filepath):
                os.remove(filepath)
            skipped += 1

    print(f"\nDone. Saved: {saved}, Skipped: {skipped}")


if __name__ == "__main__":
    main()
