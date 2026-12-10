#!/usr/bin/env python3
"""Build the Round Angle site into _site/ (plain HTML, no dependencies).

    python3 build.py                  build _site/
    python3 build.py --serve          build, then preview at http://localhost:8000
    python3 build.py --base /repo     prefix links, for a username.github.io/repo URL

Content lives in content/ (pages and project data) and assets/ (CSS, images).
GitHub Actions runs this same script on every push (.github/workflows/deploy.yml).
"""
from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
ASSETS = ROOT / "assets"
OUT = ROOT / "_site"

SITE_URL = "https://www.roundangle.tv"
SITE_TITLE = "ROUND ANGLE"
SUBTITLE = "ROUND ANGLE screen content"
DESCRIPTION = "Event Visuals (screen content) for Concert Performances and Corporate Events."

# Articles is still built at /articles/ but deliberately left out of the menu.
NAV = [("Projects", "/projects/"), ("About", "/about/"), ("Contact", "/contact/")]

# (label, url, icon)
SOCIAL = [
    ("Email", "mailto:andrew@roundangle.tv", "email"),
    ("Fact Sheet", "https://docs.google.com/document/d/1B6q9TJCbN5hsojCQyfpDcTnHw67j_xN5qOHB3ewz1kA/edit", "doc"),
    ("LinkedIn", "https://www.linkedin.com/in/roundangle", "linkedin"),
    ("Instagram", "https://www.instagram.com/round_angle_design/", "instagram"),
]

ICONS = {
    "email": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="3" y="5" width="18" height="14" rx="1.5"/><path d="m3.5 6.5 8.5 6.5 8.5-6.5"/></svg>',
    "doc": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="5" y="3" width="14" height="18" rx="1.5"/><path d="M8.5 8h7M8.5 12h7M8.5 16h4"/></svg>',
    "linkedin": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9.5h4V21H3zM9.5 9.5h3.8v1.6h.05c.53-1 1.83-2.05 3.77-2.05 4.03 0 4.78 2.65 4.78 6.1V21h-4v-5.1c0-1.22-.02-2.79-1.7-2.79-1.7 0-1.96 1.33-1.96 2.7V21h-4z"/></svg>',
    "instagram": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1.1" fill="currentColor" stroke="none"/></svg>',
}

# content/pages/<name>.html -> output path, nav label, page title
PAGES = [
    ("home", "/", None, None),
    ("about", "/about/", "About", "About"),
    ("articles", "/articles/", "Articles", "Articles"),
    ("contact", "/contact/", "Contact", "Contact"),
]

BASE = ""  # set from --base


def esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def url(path: str) -> str:
    """Site-relative path -> link that respects --base."""
    if path.startswith(("http://", "https://", "mailto:", "//")):
        return path
    return BASE + "/" + path.lstrip("/")


# ---------------------------------------------------------------- layout

def layout(body: str, *, path: str, title: str | None = None, active: str | None = None,
           home: bool = False, description: str = DESCRIPTION, extra_head: str = "") -> str:
    page_title = f"{title} — {SITE_TITLE}" if title else SITE_TITLE
    nav_items = []
    for label, href in NAV:
        current = ' class="active" aria-current="page"' if label == active else ""
        nav_items.append(f'<li><a href="{url(href)}"{current}>{label}</a></li>')
    logo = "" if home else (
        f'<a class="logo" href="{url("/")}"><img src="{url("/assets/img/site/logo.png")}" '
        f'alt="{SITE_TITLE}" width="75" height="75"></a>'
    )
    social = "".join(
        f'<li><a href="{esc(href)}" target="_blank" rel="noopener" aria-label="{label}" title="{label}">{ICONS[icon]}</a></li>'
        for label, href, icon in SOCIAL
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(page_title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{SITE_URL}{path}">
<meta property="og:site_name" content="{SITE_TITLE}">
<meta property="og:title" content="{esc(page_title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{SITE_URL}{path}">
<meta property="og:type" content="website">
<meta property="og:image" content="{SITE_URL}/assets/img/site/logo.png">
<meta name="twitter:card" content="summary">
<link rel="icon" href="{url("/assets/img/site/favicon.ico")}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Sans+3:ital,wght@0,300;0,400;0,700;1,300&display=swap">
<link rel="stylesheet" href="{url("/assets/css/site.css")}">
{extra_head}</head>
<body class="{'is-home' if home else ''}">
<div class="canvas">
<header class="site-header">
  <nav class="main-nav" aria-label="Main"><ul>{''.join(nav_items)}</ul></nav>
  <div class="brand">{logo}<a class="subtitle" href="{url("/")}">{SUBTITLE}</a></div>
</header>
<main id="page">
{body}
</main>
<footer class="site-footer"><ul class="social">{social}</ul></footer>
</div>
</body>
</html>
"""


# ---------------------------------------------------------------- projects

def load_projects() -> list[dict]:
    order_file = CONTENT / "projects.json"
    if not order_file.exists():
        sys.exit("content/projects.json not found. Run: python3 tools/import_squarespace.py")
    projects = []
    for slug in json.loads(order_file.read_text(encoding="utf-8")):
        data_file = CONTENT / "projects" / f"{slug}.json"
        if not data_file.exists():
            print(f"  ! skipping {slug}: {data_file.relative_to(ROOT)} is missing")
            continue
        data = json.loads(data_file.read_text(encoding="utf-8"))
        desc_file = CONTENT / "projects" / f"{slug}.html"
        data["slug"] = slug
        data["description"] = desc_file.read_text(encoding="utf-8") if desc_file.exists() else ""
        projects.append(data)
    return projects


def render_media(item: dict, title: str, n: int) -> str:
    caption = f"<figcaption>{esc(item['caption'])}</figcaption>" if item.get("caption") else ""
    if item.get("type") == "video":
        return (
            f'<figure class="media video" style="aspect-ratio:{esc(item.get("aspect", "16/9"))}">'
            f'<iframe src="{esc(item["embed"])}" title="{esc(title)} — video" loading="lazy" '
            f'allow="autoplay; fullscreen; picture-in-picture; encrypted-media" allowfullscreen></iframe>'
            f"{caption}</figure>"
        )
    dims = f' width="{item["width"]}" height="{item["height"]}"' if item.get("width") and item.get("height") else ""
    alt = item.get("alt") or f"{title} — image {n}"
    lazy = "eager" if n == 1 else "lazy"
    return (f'<figure class="media"><img src="{url(item["src"])}" alt="{esc(alt)}"{dims} '
            f'loading="{lazy}" decoding="async">{caption}</figure>')


def project_grid(projects: list[dict], current: str | None = None) -> str:
    cells = []
    for p in projects:
        cls = ' class="is-current"' if p["slug"] == current else ""
        thumb = f'<img src="{url(p["thumbnail"])}" alt="" loading="lazy" decoding="async">' if p.get("thumbnail") else ""
        cells.append(
            f'<li{cls}><a href="{url("/" + p["slug"] + "/")}"><span class="thumb">{thumb}</span>'
            f'<span class="thumb-title">{esc(p["title"])}</span></a></li>'
        )
    return f'<ul class="project-grid">{"".join(cells)}</ul>'


def project_page(projects: list[dict], i: int) -> str:
    p = projects[i]
    images = 0
    media = []
    for item in p.get("items", []):
        if item.get("type") == "image":
            images += 1
        media.append(render_media(item, p["title"], images if item.get("type") == "image" else 0))
    prev_link = (f'<a href="{url("/" + projects[i - 1]["slug"] + "/")}" rel="prev">prev</a>'
                 if i > 0 else '<span class="disabled">prev</span>')
    next_link = (f'<a href="{url("/" + projects[i + 1]["slug"] + "/")}" rel="next">next</a>'
                 if i < len(projects) - 1 else '<span class="disabled">next</span>')
    return f"""<article class="project">
  <div class="project-meta">
    <h1 class="project-title">{esc(p["title"])}</h1>
    <div class="project-description">
{p["description"]}    </div>
  </div>
  <div class="image-list">
    {chr(10).join("    " + m for m in media).lstrip()}
  </div>
</article>
<nav class="project-nav" aria-label="Projects">{prev_link} / {next_link}</nav>
{project_grid(projects, current=p["slug"])}"""


def first_paragraph_text(desc: str) -> str:
    import re
    m = re.search(r"<p>(.*?)</p>", desc or "", re.S)
    text = re.sub(r"<[^>]+>", "", m.group(1)) if m else ""
    text = html.unescape(text).strip()
    return (text[:157] + "…") if len(text) > 160 else (text or DESCRIPTION)


# Old Squarespace links looked like /projects#/rhbb24/ — send those to /rhbb24/
HASH_REDIRECT = """<script>
(function(){var m=location.hash.match(/^#\\/([\\w-]+)\\/?$/);if(m)location.replace("%s/"+m[1]+"/");})();
</script>
"""


# ---------------------------------------------------------------- output

def write(path: str, content: str) -> None:
    dest = OUT / path.strip("/") / "index.html" if not path.endswith(".html") else OUT / path.lstrip("/")
    if path == "/":
        dest = OUT / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding="utf-8")


def sync_assets() -> int:
    """Copy assets/ to _site/assets/, only files that changed; remove files that are gone."""
    src_root, dst_root = ASSETS, OUT / "assets"
    copied = 0
    wanted = set()
    for src in src_root.rglob("*"):
        if src.is_dir() or src.name.startswith(".") or src.suffix == ".part":
            continue
        rel = src.relative_to(src_root)
        wanted.add(rel)
        dst = dst_root / rel
        s = src.stat()
        if dst.exists():
            d = dst.stat()
            if d.st_size == s.st_size and int(d.st_mtime) >= int(s.st_mtime):
                continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1
    if dst_root.exists():
        for dst in sorted(dst_root.rglob("*"), reverse=True):
            rel = dst.relative_to(dst_root)
            if dst.is_file() and rel not in wanted:
                dst.unlink()
            elif dst.is_dir() and not any(dst.iterdir()):
                dst.rmdir()
    return copied


def clean_output() -> None:
    """Remove everything in _site/ except assets/ (synced separately, it's big)."""
    OUT.mkdir(exist_ok=True)
    for child in OUT.iterdir():
        if child.name == "assets":
            continue
        shutil.rmtree(child) if child.is_dir() else child.unlink()


def build() -> None:
    projects = load_projects()
    clean_output()
    copied = sync_assets()

    for name, path, active, title in PAGES:
        src = CONTENT / "pages" / f"{name}.html"
        body = src.read_text(encoding="utf-8").replace("{{base}}", BASE)
        write(path, layout(body, path=path, title=title, active=active, home=(name == "home")))

    write("/projects/", layout(
        '<h1 class="visually-hidden">Projects</h1>\n' + project_grid(projects),
        path="/projects/", title="Projects", active="Projects",
        extra_head=HASH_REDIRECT % BASE,
    ))
    for i, p in enumerate(projects):
        path = f"/{p['slug']}/"
        write(path, layout(project_page(projects, i), path=path, title=p["title"], active="Projects",
                           description=first_paragraph_text(p["description"])))

    write("/404.html", layout(
        f'<h1>Page not found</h1><p>That page has moved or no longer exists. '
        f'Try the <a href="{url("/projects/")}">projects</a>.</p>',
        path="/404.html", title="Not found"))

    urls = [path for _, path, _, _ in PAGES] + ["/projects/"] + [f"/{p['slug']}/" for p in projects]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{SITE_URL}{u}</loc></url>\n" for u in urls)
        + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    missing = [it["src"] for p in projects for it in p.get("items", [])
               if it.get("type") == "image" and not (ROOT / it["src"]).exists()]
    print(f"Built {len(projects)} projects and {len(PAGES) + 2} pages into _site/ ({copied} asset files copied).")
    if missing:
        print(f"  ! {len(missing)} images listed in content/ are missing from assets/ — "
              f"re-run tools/import_squarespace.py. First: {missing[0]}")


def serve(port: int) -> None:
    import functools
    import http.server
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        print(f"Previewing at http://localhost:{port}{BASE}/  (Ctrl+C to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


def main() -> None:
    global BASE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--serve", action="store_true", help="preview the built site locally")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--base", default=os.environ.get("SITE_BASE", ""),
                    help="path prefix, e.g. /roundangle for username.github.io/roundangle")
    args = ap.parse_args()
    BASE = args.base.rstrip("/")
    if BASE and not BASE.startswith("/"):
        BASE = "/" + BASE
    build()
    if args.serve:
        if BASE:
            print("Note: --serve with --base only works if _site is served under that path; "
                  "drop --base for local previews.")
        serve(args.port)


if __name__ == "__main__":
    main()
