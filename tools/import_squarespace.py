#!/usr/bin/env python3
"""Copy projects and images from the live Squarespace site into this folder.

Run once from the folder root (needs internet access):

    python3 tools/import_squarespace.py

What it does
  * reads every project from Squarespace's JSON view (?format=json)
  * writes content/projects.json (project order) and, for each project,
    content/projects/<slug>.json (media list) and <slug>.html (description)
  * downloads web-sized project images to assets/img/projects/<slug>/
  * downloads the logo, favicon, home image and About/Articles images to
    assets/img/site/

Re-running is safe: images that already exist are skipped, and project
.json/.html files are left alone (so your edits survive) unless --force.
Video stays where it is (framerate.tv, Vimeo, YouTube); only the embed
links are copied.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import html
import json
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SITE = "https://www.roundangle.tv"
CDN = "https://images.squarespace-cdn.com/content/v1/5468e11ce4b0f5f7e6be34b1/"
ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
PROJECT_WIDTH = "1500w"  # Squarespace size variant used for project images
THUMB_WIDTH = "750w"     # size used for the project grid thumbnails
UA = "Mozilla/5.0 (Macintosh) roundangle-import/1.0"

# Images used by the hand-written pages: local path -> (CDN path, size variant)
SITE_IMAGES = {
    "site/logo.png": ("5717fd00-a685-4bb5-b7fc-0405ddc7c619/RA_Logo_1000px_03_noPad.png", "500w"),
    "site/favicon.ico": ("7a7ec411-d696-4090-92d3-3306adf92005/favicon.ico", None),
    "site/home.png": ("a529d8b6-27b1-47e2-8b01-094bbc611350/RA_Home_BGD_C_v2312151615.png", "2500w"),
    "site/about/headshot.png": ("2d64da9e-4901-402b-8194-264487381423/RoundAngle_AndrewHildebrand_Headshot_230320_Sqr.png", "750w"),
    "site/about/gear-carry-on.png": ("c7693faf-46b8-4a48-b837-6b811edabf6c/IMG_8212.png", "1000w"),
    "site/about/gear-pelican.png": ("bf22e0ce-3f41-4537-a838-db1bdeb3ab88/IMG_8134.png", "1000w"),
    "site/articles/framework-logo.png": ("3f89bfe1-e8bc-4eec-afb0-6f07017b654f/logo_name_alpha-e1589376813688.png", "1000w"),
    "site/articles/timecode-for-live-events.png": ("2fe675fc-c111-4ef6-aef2-f47300361af9/231005_Timecode_for_Live_Events.png", "1500w"),
    "site/articles/playback-efficiency.png": ("9954040a-003d-4468-9dcd-e8cc2c50e355/231103_Playback_Efficiency.png", "1500w"),
    "site/articles/naming-for-legacy.png": ("923ecc62-633e-4b6c-a088-ebc0cf467c41/231110_Naming_For_Legacy.png", "1500w"),
    "site/clients/nike.png": ("9d0f0444-4245-4b6d-89df-6099ad70b3df/LogoGrid_000_Nike.png", "500w"),
    "site/clients/super-bowl-li.png": ("bfce8ca8-89be-40fc-a806-a22fa796b668/LogoGrid_003_SpBl_LI.png", "500w"),
    "site/clients/robin-hood.png": ("c81db430-3b0f-4333-829f-069f8cd35394/LogoGrid_010_RobinHood.png", "500w"),
    "site/clients/glow-motion.png": ("6ff57bc7-a3f3-4985-ace7-e268b308fc0a/LogoGrid_015_GlowMotion.png", "500w"),
    "site/clients/tantrum.png": ("92efa1fd-ef8f-4eac-a1c0-7dda45ab14b3/LogoGrid_011_Tantrum.png", "500w"),
    "site/clients/abbott.png": ("224d7170-685f-4318-a7d2-1da3befda2ff/LogoGrid_018_Abbott.png", "500w"),
    "site/clients/smashing-pumpkins.png": ("ba9add23-7803-496b-8dc4-158ba521518f/LogoGrid_001_SmashingPumpkins.png", "500w"),
    "site/clients/super-bowl-liii.png": ("3ecc943a-66fd-4d3b-b4d0-2d434ab30db1/LogoGrid_004_SpBl_LIII.png", "500w"),
    "site/clients/linda-strawberry.png": ("8649919c-e5af-4d78-a8b8-838c18f1364c/LogoGrid_012_LindaStrawberry.png", "500w"),
    "site/clients/iab.png": ("6254610e-1c08-4527-a9b2-319a11c9fc1e/LogoGrid_016_IAB.png", "500w"),
    "site/clients/save-the-children.png": ("7a48af3d-f197-43cc-a913-2a4ef68f855b/LogoGrid_009_SaveTheChildren.png", "500w"),
    "site/clients/turner.png": ("4ec76b67-a02f-434c-80c7-dd9d0330a1f8/LogoGrid_017_Turner.png", "500w"),
    "site/clients/spotify.png": ("ccbf9394-4e84-4600-84ac-a346117b06c8/LogoGrid_002_Spotify.png", "500w"),
    "site/clients/bon-jovi.png": ("db3cf0e1-38f6-4ea9-92a2-0ef31d907961/LogoGrid_006_BonJovi.png", "500w"),
    "site/clients/nimblist.png": ("bad29153-ff9e-4d6d-a661-935e91c75952/LogoGrid_014_Nimblist.png", "500w"),
    "site/clients/luke-bryan.png": ("f415a488-1e27-452c-9b54-bd2c714dea19/LogoGrid_007_LukeBryan.png", "500w"),
    "site/clients/dierks-bentley.png": ("7683d089-2bd6-47d5-89e6-d9f7a593c48c/LogoGrid_008_DierksBentley.png", "500w"),
}

CONTENT_TYPE_EXT = {
    "image/webp": ".webp", "image/jpeg": ".jpg", "image/jpg": ".jpg", "image/png": ".png",
    "image/gif": ".gif", "image/avif": ".avif",
}


class ImportError_(RuntimeError):
    pass


def _ssl_context() -> ssl.SSLContext:
    try:
        import certifi  # optional; fixes python.org builds without system certs
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


SSL_CTX = _ssl_context()


def fetch(url: str, accept: str | None = None, retries: int = 3) -> tuple[bytes, str]:
    headers = {"User-Agent": UA}
    if accept:
        headers["Accept"] = accept
    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=60, context=SSL_CTX) as r:
                return r.read(), r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                raise ImportError_(f"{url}: HTTP {e.code}") from e
            last = e
        except urllib.error.URLError as e:
            if isinstance(e.reason, ssl.SSLCertVerificationError):
                raise ImportError_(
                    "SSL certificate check failed. Run 'Install Certificates.command' "
                    "in /Applications/Python 3.x, or: pip3 install certifi"
                ) from e
            last = e
        except (TimeoutError, ConnectionError) as e:
            last = e
        time.sleep(1.5 * (attempt + 1))
    raise ImportError_(f"{url}: {last}")


def get_json(path: str) -> dict:
    body, _ = fetch(f"{SITE}{path}?format=json")
    return json.loads(body)


def norm_url(url: str) -> str:
    if not url:
        return ""
    if url.startswith("//"):
        url = "https:" + url
    return url.replace("http://", "https://", 1)


def safe_name(filename: str | None, fallback: str) -> str:
    stem = Path(filename).stem if filename else fallback
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-._")
    return (stem or fallback)[:80]


def scaled_size(original: str, width: str) -> tuple[int | None, int | None]:
    try:
        w, h = (int(v) for v in original.lower().split("x"))
    except (ValueError, AttributeError):
        return None, None
    max_w = int(width.rstrip("w"))
    if w > max_w:
        h, w = round(h * max_w / w), max_w
    return w, h


IFRAME_SRC = re.compile(r"<iframe[^>]*?\ssrc=[\"']([^\"']+)", re.I)


def parse_embed(markup: str) -> tuple[str | None, str]:
    m = IFRAME_SRC.search(markup or "")
    if not m:
        return None, "16/9"
    src = html.unescape(m.group(1))
    if src.startswith("//"):
        src = "https:" + src
    aspect = "16/9"
    pad = re.search(r"padding:\s*([\d.]+)%", markup)
    w = re.search(r"\swidth=[\"'](\d+)", markup)
    h = re.search(r"\sheight=[\"'](\d+)", markup)
    if pad and float(pad.group(1)) > 0:
        aspect = f"{100 / float(pad.group(1)):.4g}"
    elif w and h and int(h.group(1)) > 0:
        aspect = f"{w.group(1)}/{h.group(1)}"
    return src, aspect


def clean_description(desc: str) -> str:
    d = (desc or "").replace('href="ttps://', 'href="https://')  # typo on the old site
    d = re.sub(r"</p>\s*<p", "</p>\n<p", d)
    return d.strip() + "\n"


def existing_download(base: Path) -> Path | None:
    for p in base.parent.glob(base.name + ".*"):
        if p.suffix != ".part":
            return p
    return None


def download_image(url: str, base: Path, width: str, webp: bool) -> tuple[Path, int]:
    """Download url to base.<ext>, extension taken from the response. Skips existing."""
    found = existing_download(base)
    if found:
        return found, 0
    data, ctype = fetch(f"{url}?format={width}", accept="image/webp,image/*;q=0.8" if webp else "image/*")
    ext = CONTENT_TYPE_EXT.get(ctype.split(";")[0].strip().lower()) or Path(url).suffix.lower() or ".jpg"
    if ext == ".jpeg":
        ext = ".jpg"
    base.parent.mkdir(parents=True, exist_ok=True)
    dest = base.with_name(base.name + ext)
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(data)
    tmp.replace(dest)
    return dest, len(data)


def download_to(url: str, dest: Path, width: str | None) -> int:
    """Download url to an exact path (used for images the HTML pages refer to)."""
    if dest.exists():
        return 0
    data, _ = fetch(f"{url}?format={width}" if width else url, accept="image/*")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(data)
    tmp.replace(dest)
    return len(data)


def media_from_item(item: dict, index: int, slug: str) -> dict | None:
    oembed = item.get("oembed") or (item.get("structuredContent") or {}).get("oembed") or {}
    if item.get("recordTypeLabel") == "video" or oembed.get("html"):
        src, aspect = parse_embed(oembed.get("html", ""))
        if not src:
            print(f"    ! {slug} item {index}: video without an embed link, skipped")
            return None
        return {"type": "video", "embed": src, "aspect": aspect}
    url = norm_url(item.get("assetUrl", ""))
    if not url:
        return None
    media = {
        "type": "image",
        "_url": url,
        "_base": f"assets/img/projects/{slug}/{index:03d}_{safe_name(item.get('filename'), 'image')}",
        "_size": item.get("originalSize", ""),
    }
    caption = re.sub(r"<[^>]+>", "", item.get("body") or "").strip() or (item.get("title") or "").strip()
    if caption:
        media["caption"] = caption
    return media


def folder_size_mb(path: Path) -> float:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / 1_048_576


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="overwrite content/projects/*.json and *.html")
    ap.add_argument("--no-webp", action="store_true", help="keep JPEG/PNG instead of asking the CDN for WebP")
    ap.add_argument("--jobs", type=int, default=6, help="parallel downloads (default 6)")
    args = ap.parse_args()

    try:
        print("Reading the project list from", SITE)
        index = get_json("/projects")
        slugs = [c["urlId"] for c in index["collection"].get("collections", [])]
        if not slugs:
            print("No projects found on /projects. Nothing to import.")
            return 1

        projects: dict[str, dict] = {}
        for slug in slugs:
            data = get_json(f"/{slug}")
            coll = data["collection"]
            media = [m for i, it in enumerate(data.get("items", []), 1) if (m := media_from_item(it, i, slug))]
            thumb_url = norm_url((coll.get("mainImage") or {}).get("assetUrl", ""))
            if not thumb_url:
                thumb_url = next((m["_url"] for m in media if m["type"] == "image"), "")
            projects[slug] = {"title": coll.get("title", slug), "description": coll.get("description", ""),
                              "media": media, "thumb_url": thumb_url, "thumb": {}}
            n_img = sum(m["type"] == "image" for m in media)
            print(f"  {slug}: {n_img} images, {len(media) - n_img} videos")
    except ImportError_ as e:
        print(f"\nCouldn't read the site: {e}")
        return 1

    tasks = []
    for slug, p in projects.items():
        for m in p["media"]:
            if m["type"] == "image":
                tasks.append((m, m["_url"], ROOT / m["_base"], PROJECT_WIDTH))
        if p["thumb_url"]:
            tasks.append((p["thumb"], p["thumb_url"], ROOT / f"assets/img/projects/{slug}/thumb", THUMB_WIDTH))

    print(f"\nDownloading {len(tasks)} project images (existing files are skipped)…")
    errors: list[str] = []
    fetched = 0
    with cf.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        futures = {pool.submit(download_image, url, base, width, not args.no_webp): (target, url)
                   for target, url, base, width in tasks}
        for n, fut in enumerate(cf.as_completed(futures), 1):
            target, url = futures[fut]
            try:
                dest, nbytes = fut.result()
                target["src"] = dest.relative_to(ROOT).as_posix()
                fetched += nbytes
            except ImportError_ as e:
                errors.append(str(e))
            print(f"\r  {n}/{len(tasks)}  ({fetched / 1_048_576:.0f} MB new)", end="", flush=True)
    print()

    print("Downloading logo, home, About and Articles images…")
    for rel, (path, width) in SITE_IMAGES.items():
        try:
            fetched += download_to(CDN + path, ROOT / "assets" / "img" / rel, width)
        except ImportError_ as e:
            errors.append(str(e))

    (CONTENT / "projects").mkdir(parents=True, exist_ok=True)
    order_file = CONTENT / "projects.json"
    if args.force or not order_file.exists():
        order_file.write_text(json.dumps(slugs, indent=2) + "\n", encoding="utf-8")

    kept = 0
    for slug, p in projects.items():
        items = []
        for m in p["media"]:
            if m["type"] == "image":
                if "src" not in m:
                    continue  # download failed; listed in errors
                entry = {"type": "image", "src": m["src"]}
                w, h = scaled_size(m["_size"], PROJECT_WIDTH)
                if w and h:
                    entry.update(width=w, height=h)
                if m.get("caption"):
                    entry["caption"] = m["caption"]
            else:
                entry = {k: v for k, v in m.items() if not k.startswith("_")}
            items.append(entry)
        record = {"title": p["title"], "thumbnail": p["thumb"].get("src", ""),
                  "squarespace_url": f"{SITE}/{slug}/", "items": items}
        jpath = CONTENT / "projects" / f"{slug}.json"
        hpath = CONTENT / "projects" / f"{slug}.html"
        if args.force or not jpath.exists():
            jpath.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        else:
            kept += 1
        if args.force or not hpath.exists():
            hpath.write_text(clean_description(p["description"]), encoding="utf-8")

    img_dir = ROOT / "assets" / "img"
    print(f"\nDone: {len(projects)} projects, {fetched / 1_048_576:.0f} MB downloaded this run.")
    print(f"assets/img is {folder_size_mb(img_dir):.0f} MB (GitHub Pages limit for a published site: 1 GB).")
    if kept:
        print(f"Kept {kept} existing project .json files (use --force to overwrite).")
    if errors:
        print(f"\n{len(errors)} downloads failed — re-run the script to retry them:")
        for e in errors[:20]:
            print("  ", e)
        return 1
    print("\nNext: python3 build.py --serve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
