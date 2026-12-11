#!/usr/bin/env python3
"""Add a project page from a folder of photos, movies and text.

    python3 tools/add_project.py _IMPORT/<Folder> --dry-run   # show the plan, change nothing
    python3 tools/add_project.py _IMPORT/<Folder>             # do it
    python3 tools/add_project.py _IMPORT/<Folder> --replace   # re-run for a project already added

What the folder holds (see README "Adding a project"):
  <Name>__0001.jpg …   photos: jpg, jpeg, png, tif, tiff or webp
  <Name>__0005.mov …   movies: mov, mp4 or m4v, uploaded to FrameRate
  Text.txt             first line is the title; then description paragraphs,
                       a "role" section and a "collaboration" section
  thumb.png            optional grid thumbnail (otherwise the first photo)

Photos and movies go on the page in order of the part of the name after "__"
(0001, 0002, …, 0031, 0031_B, …). Videos already on FrameRate can join in too:
--framerate-prefix SmashingPumpkins adds every library video whose title starts
with that, ordered by the number in its title.

Movies are uploaded with the FrameRate API, into a library folder named after the
import folder, then published. A movie whose title is already in your library is
reused, not uploaded again, so re-running is safe. The API token is read from the
macOS Keychain (service "framerate-api") or the FRAMERATE_TOKEN variable. Needs
cwebp for photos (brew install webp). Standard library only otherwise.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.framerate.tv/v1"
EMBED_PARAMS = "primary_color=%23ffffff&track_color=%23ffffff&theme=minimal"
PHOTO_EXT = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}
MOVIE_TYPES = {".mov": "video/quicktime", ".mp4": "video/mp4", ".m4v": "video/x-m4v"}
IMAGE_WIDTH, THUMB_WIDTH = 1500, 750
READY_TIMEOUT = 45 * 60  # seconds to wait for FrameRate to finish processing


# ---------------------------------------------------------------- ordering

def order_key(name: str) -> str:
    """'SmashingPumpkins__0031_B' -> '0031 B'; 'SmashingPumpkins  0005' -> '0005'."""
    if "__" in name:
        name = name.split("__", 1)[1]
    else:
        m = re.search(r"\d.*$", name)
        name = m.group(0) if m else name
    return re.sub(r"[_\s]+", " ", name).strip().lower()


def video_title(path: Path) -> str:
    """The FrameRate title for a movie file, the same way FrameRate's own uploader names it."""
    return path.stem.replace("_", " ")


def same_title(a: str, b: str) -> bool:
    return re.sub(r"\s+", " ", a).strip().lower() == re.sub(r"\s+", " ", b).strip().lower()


# ---------------------------------------------------------------- FrameRate API

def get_token() -> str | None:
    if os.environ.get("FRAMERATE_TOKEN"):
        return os.environ["FRAMERATE_TOKEN"].strip()
    try:
        out = subprocess.run(["security", "find-generic-password", "-s", "framerate-api", "-w"],
                             capture_output=True, text=True, check=True)
        return out.stdout.strip() or None
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


class FrameRate:
    def __init__(self, token: str):
        self.token = token

    def call(self, method: str, path: str, body: dict | None = None, params: dict | None = None,
             idempotent: bool = False) -> dict:
        url = API + path + ("?" + urlencode(params) if params else "")
        # A named User-Agent: Cloudflare in front of the API rejects Python's default one (error 1010).
        headers = {"Authorization": f"Bearer {self.token}", "Accept": "application/json",
                   "User-Agent": "portfolio-add-project/1.0"}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        if idempotent:
            headers["Idempotency-Key"] = str(uuid.uuid4())
        for attempt in range(5):
            try:
                with urlopen(Request(url, data=data, method=method, headers=headers), timeout=60) as r:
                    return json.loads(r.read() or b"{}").get("data") or {}
            except HTTPError as e:
                if e.code == 429 or e.code >= 500:
                    time.sleep(int(e.headers.get("Retry-After") or 5 * (attempt + 1)))
                    continue
                detail = e.read().decode(errors="replace")[:400]
                sys.exit(f"FrameRate API {method} {path} failed: HTTP {e.code} {detail}")
        sys.exit(f"FrameRate API {method} {path} kept failing; try again later.")

    def list_all(self, path: str) -> list[dict]:
        items, cursor = [], None
        while True:
            params = {"limit": 100, **({"cursor": cursor} if cursor else {})}
            page = self.call("GET", path, params=params)
            items += page.get("items", [])
            cursor = page.get("next_cursor")
            if not cursor:
                return items

    def folder_id(self, name: str) -> str:
        for f in self.list_all("/library_folders"):
            if f["name"] == name and not f.get("parent_id"):
                return f["id"]
        return self.call("POST", "/library_folders", {"name": name}, idempotent=True)["id"]

    def upload(self, path: Path, title: str, visibility: str) -> str:
        size = path.stat().st_size
        meta = {"title": title, "privacy": {"visibility": visibility}}
        init = self.call("POST", "/uploads", {"filename": path.name, "size": size,
                                              "content_type": MOVIE_TYPES[path.suffix.lower()],
                                              "metadata": meta}, idempotent=True)
        part_size, urls = init["part_size"], init["urls"]
        sent = [0]

        def put(n: int) -> dict:
            with open(path, "rb") as f:
                f.seek((n - 1) * part_size)
                chunk = f.read(part_size)
            for attempt in range(4):
                try:
                    req = Request(urls[str(n)], data=chunk, method="PUT",
                                  headers={"Content-Type": "application/octet-stream"})
                    with urlopen(req, timeout=300) as r:
                        etag = r.headers["ETag"]  # keep the quotes, as FrameRate asks
                    sent[0] += len(chunk)
                    print(f"\r    {path.name}: {sent[0] * 100 // size}%", end="", flush=True)
                    return {"PartNumber": n, "ETag": etag}
                except OSError:
                    if attempt == 3:
                        raise
                    time.sleep(3 * (attempt + 1))

        try:
            with ThreadPoolExecutor(4) as pool:
                parts = list(pool.map(put, sorted(int(n) for n in urls)))
        except BaseException:
            self.call("POST", f"/uploads/{init['upload_id']}/abort",
                      {"s3_upload_id": init["s3_upload_id"], "key": init["key"]})
            raise
        print()
        done = self.call("POST", f"/uploads/{init['upload_id']}/complete",
                         {"s3_upload_id": init["s3_upload_id"], "key": init["key"],
                          "parts": parts, "metadata": meta})
        return done["video_id"]

    def wait_ready(self, video_id: str, title: str, deadline: float) -> dict:
        while True:
            v = self.call("GET", f"/videos/{video_id}")
            if v.get("status") == "ready":
                return v
            if v.get("status") in ("failed", "errored", "trashed"):
                sys.exit(f"FrameRate could not process '{title}' (status {v.get('status')}).")
            if time.time() > deadline:
                print(f"  ! '{title}' is still processing; using 16/9 for its shape. Re-run later to update it.")
                return v
            time.sleep(15)


def aspect(video: dict) -> str:
    m = re.match(r"\s*(\d+(?:\.\d+)?)\s*[:x/]\s*(\d+(?:\.\d+)?)", str(video.get("aspect_ratio") or ""))
    return f"{m.group(1)}/{m.group(2)}" if m else "16/9"


# ---------------------------------------------------------------- photos

def pixel_size(path: Path) -> tuple[int, int]:
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)],
                         capture_output=True, text=True, check=True).stdout
    w, h = (int(x) for x in re.findall(r"pixel(?:Width|Height): (\d+)", out))
    return w, h


def to_webp(src: Path, dest: Path, max_width: int) -> tuple[int, int]:
    """Write src as WebP at most max_width wide. Returns the written size."""
    w, h = pixel_size(src)
    if src.suffix.lower() == ".webp" and w <= max_width:
        shutil.copyfile(src, dest)
        return w, h
    tmp = None
    if src.suffix.lower() in (".tif", ".tiff"):  # cwebp reads TIFF poorly; go through PNG
        tmp = dest.with_suffix(".tmp.png")
        subprocess.run(["sips", "-s", "format", "png", str(src), "--out", str(tmp)],
                       capture_output=True, check=True)
        src = tmp
    resize = ["-resize", str(max_width), "0"] if w > max_width else []
    subprocess.run(["cwebp", "-quiet", "-q", "82", "-metadata", "none", *resize, str(src), "-o", str(dest)],
                   check=True)
    if tmp:
        tmp.unlink()
    return (max_width, round(h * max_width / w)) if w > max_width else (w, h)


# ---------------------------------------------------------------- text

URL_RE = re.compile(r"^(https?://\S+|[\w-]+(\.[\w-]+)+(/\S*)?)$", re.I)
DASHES = re.compile(r"\s*(?:--|—|–)\s*")


def esc(s: str) -> str:
    return html.escape(s, quote=False)


def credit_line(text: str, link: str | None) -> str:
    parts = [p.strip() for p in DASHES.split(text) if p.strip()]
    names, roles = (parts[:-1], parts[-1]) if len(parts) > 1 else (parts, "")
    name = " / ".join(n.upper() for n in names)
    roles = " | ".join(r.strip() for r in re.split(r"\s*(?:,|\||\s&\s)\s*", roles) if r.strip())
    if link:
        href = link if link.startswith("http") else "https://" + link
        out = f'<a target="_blank" href="{html.escape(href)}">{esc(name)}</a>'
    else:
        out = f'<span class="credit">{esc(name)}</span>'
    return out + (f"—{esc(roles)}" if roles else "")


def parse_text(path: Path) -> tuple[str | None, str]:
    """Text.txt -> (title, description HTML in the site's style). A first draft to proofread."""
    lines = [l.strip() for l in path.read_text(encoding="utf-8-sig").splitlines()]
    while lines and not lines[0]:
        lines.pop(0)
    title = DASHES.sub("—", lines.pop(0)) if lines else None
    section, desc, role, credits = "desc", [], [], []
    for line in lines:
        low = line.lower().rstrip(":").strip()
        if low in ("role", "roles"):
            section = "role"
        elif low in ("collaboration", "collaborators", "credits"):
            section = "collab"
        elif not line:
            continue
        elif section == "desc":
            desc.append(f"<p>{esc(line)}</p>")
        elif section == "role":
            role.append(esc(line))
        elif URL_RE.match(line) and credits and credits[-1][1] is None:
            credits[-1][1] = line
        else:
            credits.append([line, None])
    out = desc[:]
    if role:
        out += ["<p></p>", "<p><em>role</em><br>" + "<br>".join(role) + "</p>"]
    if credits:
        out += ["<p></p>", "<p><em>collaboration</em><br>"
                + "<br>".join(credit_line(t, l) for t, l in credits) + "</p>"]
    return title, "\n".join(out + ["<p></p>"]) + "\n"


# ---------------------------------------------------------------- main

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path, help="the import folder, e.g. _IMPORT/My-Project-2027")
    ap.add_argument("--slug", help="URL name (default: the folder name in lower case)")
    ap.add_argument("--title", help="page title (default: first line of Text.txt)")
    ap.add_argument("--framerate-prefix", help="also include library videos whose title starts with this")
    ap.add_argument("--framerate-folder", help="FrameRate library folder for uploads (default: the folder name)")
    ap.add_argument("--visibility", choices=["public", "unlisted", "owner_only"], default="public",
                    help="who can watch new uploads; owner_only = embed only (paid plan). Default public")
    ap.add_argument("--replace", action="store_true", help="allow updating a project that already exists")
    ap.add_argument("--rewrite-text", action="store_true", help="rebuild <slug>.html from Text.txt even if it exists")
    ap.add_argument("--dry-run", action="store_true", help="show what would happen and change nothing")
    args = ap.parse_args()

    src = args.folder.resolve()
    if not src.is_dir():
        sys.exit(f"No such folder: {args.folder}")
    if any(part.lower() == "_not_yet" for part in src.parts):
        sys.exit("That folder is in _IMPORT/_Not_Yet, which is never imported. "
                 "Move it up into _IMPORT/ when it's ready.")
    slug = args.slug or re.sub(r"[^a-z0-9]+", "-", src.name.lower()).strip("-")
    json_path = ROOT / "content/projects" / f"{slug}.json"
    html_path = json_path.with_suffix(".html")
    img_dir = ROOT / "assets/img/projects" / slug
    if json_path.exists() and not args.replace:
        if not args.dry_run:
            sys.exit(f"{slug} already exists. Add --replace to update it.")
        print(f"  ! {slug} already exists: the real run will need --replace")

    files = [p for p in src.iterdir() if p.is_file() and not p.name.startswith(".")]
    photos = [p for p in files if p.suffix.lower() in PHOTO_EXT and p.stem.lower() != "thumb"]
    movies = [p for p in files if p.suffix.lower() in MOVIE_TYPES]
    thumb = next((p for p in files if p.stem.lower() == "thumb" and p.suffix.lower() in PHOTO_EXT), None)
    text = next((p for p in files if p.name.lower() == "text.txt"), None)

    title, desc_html = parse_text(text) if text else (None, "")
    title = args.title or title or src.name.replace("-", " ")

    # Every page item as (order key, kind, payload); videos resolved below.
    entries: list[tuple[str, str, object]] = [(order_key(p.stem), "photo", p) for p in photos]

    fr, library = None, []
    if movies or args.framerate_prefix:
        token = get_token()
        if not token:
            sys.exit("No FrameRate token. Store one once with:\n"
                     '  security add-generic-password -a "$USER" -s framerate-api -w\n'
                     "(paste the pat_… token at the prompt; see README).")
        fr = FrameRate(token)
        library = [v for v in fr.list_all("/videos") if v.get("status") != "trashed"]

    planned_titles = set()
    for m in movies:
        t = video_title(m)
        existing = next((v for v in library if same_title(v["title"], t)), None)
        entries.append((order_key(m.stem), "movie", (m, t, existing)))
        planned_titles.add(order_key(t))
    if args.framerate_prefix:
        for v in library:
            if v["title"].lower().startswith(args.framerate_prefix.lower()) and \
                    not any(same_title(v["title"], video_title(m)) for m in movies):
                entries.append((order_key(v["title"]), "library", v))
    entries.sort(key=lambda e: e[0])

    keys = [e[0] for e in entries]
    dupes = sorted({k for k in keys if keys.count(k) > 1 and k})
    print(f"{title}\n  slug: {slug}    items: {len(entries)}")
    for key, kind, payload in entries:
        if kind == "photo":
            print(f"  {key:<10} photo   {payload.name}")
        elif kind == "movie":
            m, t, existing = payload
            print(f"  {key:<10} video   {m.name}  ->  {'already on FrameRate' if existing else 'upload'} as '{t}'")
        else:
            print(f"  {key:<10} video   FrameRate: {payload['title']}")
    if dupes:
        print(f"  ! two items share the number {', '.join(dupes)}: check the names")
    if not text:
        print("  ! no Text.txt: the description will be empty")
    if args.dry_run:
        print("Dry run: nothing changed.")
        return

    # Videos: upload new movies, then publish and file everything in the project folder.
    if fr:
        folder = fr.folder_id(args.framerate_folder or src.name) if movies else None
        deadline = time.time() + READY_TIMEOUT
        for i, (key, kind, payload) in enumerate(entries):
            if kind == "photo":
                continue
            if kind == "movie":
                m, t, existing = payload
                if existing:
                    vid = existing["id"]
                else:
                    print(f"  uploading {m.name}")
                    vid = fr.upload(m, t, args.visibility)
            else:
                vid, t = payload["id"], payload["title"]
            v = fr.call("GET", f"/videos/{vid}")
            changes = {}
            if not v.get("published"):
                changes["published"] = True
            if kind == "movie" and folder and v.get("folder_id") != folder:
                changes["folder_id"] = folder
            if changes:
                fr.call("PATCH", f"/videos/{vid}", changes)
            entries[i] = (key, "video", (vid, t))
        for i, (key, kind, payload) in enumerate(entries):
            if kind == "video":
                vid, t = payload
                print(f"  waiting for FrameRate to finish '{t}'")
                v = fr.wait_ready(vid, t, deadline)
                entries[i] = (key, "video", {"type": "video",
                                             "embed": f"https://framerate.tv/embed/{vid}?{EMBED_PARAMS}",
                                             "aspect": aspect(v)})

    # Photos.
    img_dir.mkdir(parents=True, exist_ok=True)
    for old in img_dir.glob("*.webp"):
        old.unlink()
    items = []
    for n, (key, kind, payload) in enumerate(entries, 1):
        if kind == "video":
            items.append(payload)
            continue
        dest = img_dir / f"{n:03d}_{payload.stem}.webp"
        w, h = to_webp(payload, dest, IMAGE_WIDTH)
        items.append({"type": "image", "src": f"assets/img/projects/{slug}/{dest.name}", "width": w, "height": h})
    thumb_src = thumb or (photos and min(photos, key=lambda p: order_key(p.stem)))
    if thumb_src:
        to_webp(thumb_src, img_dir / "thumb.webp", THUMB_WIDTH)

    data = {"title": title, "thumbnail": f"assets/img/projects/{slug}/thumb.webp", "items": items}
    json_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if desc_html and (args.rewrite_text or not html_path.exists()):
        html_path.write_text(desc_html, encoding="utf-8")

    order_path = ROOT / "content/projects.json"
    order = json.loads(order_path.read_text(encoding="utf-8"))
    if slug not in order:
        order.insert(0, slug)
        order_path.write_text(json.dumps(order, indent=2) + "\n", encoding="utf-8")

    print(f"Done: {len(items)} items. Proofread content/projects/{slug}.html, then:\n"
          "  python3 build.py --serve")


if __name__ == "__main__":
    main()
