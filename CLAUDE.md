# CLAUDE.md

Context for Claude Code sessions working on this repo. Read this first, then `README.md`
(how to edit and publish) and `docs/MIGRATION.md` (what's done and what's left).

## What this is

The portfolio site for ROUND ANGLE (Andrew Hildebrand, motion design and screen content
for live events), **www.roundangle.tv**. It was rebuilt in December 2026 as a copy of the
Squarespace site so it can be hosted on **GitHub Pages**. The goal was a faithful copy of
the existing design, not a redesign.

Andrew is comfortable with Python and the command line. Keep the tooling simple enough
that he can maintain it without you.

## Commands

```sh
python3 build.py --serve              # build _site/ and preview at http://localhost:8000
python3 build.py                      # build only
python3 build.py --base /repo         # links prefixed for username.github.io/repo
python3 tools/add_project.py _IMPORT/<Folder> [--dry-run]   # new project from photos/movies/Text.txt
python3 tools/import_squarespace.py   # re-pull from Squarespace (see warnings below)
```

Pages must be viewed through `--serve` (or GitHub Pages). Opening `_site/*.html` directly
(file://) breaks every link, because links are site-root absolute (`/assets/...`).

## How it fits together

- `build.py` is the whole generator: plain Python 3.9+, standard library only. It holds
  the page layout (header, nav, footer, `<head>`), the site constants (`NAV`, `SOCIAL`,
  `SITE_URL`), and the project page and grid templates. Output goes to `_site/`, which is
  gitignored and rebuilt by GitHub Actions on every push.
- `content/pages/{home,about,articles,contact}.html` are body-only HTML fragments.
  `{{base}}` inside them is replaced with the `--base` prefix; use it for every
  site-internal `src`/`href`.
- `content/projects.json` is the ordered list of project slugs. It drives the grid and
  prev/next.
- `content/projects/<slug>.json` holds `title`, `thumbnail` and `items`. Each item is
  either `{"type":"image","src","width","height"[,"caption","alt"]}` or
  `{"type":"video","embed","aspect"}`. `squarespace_url` is for reference only.
- `content/projects/<slug>.html` is the project description (the left column), as raw HTML
  from Squarespace: `<p>` blocks, `<strong>`/`<em>` role headings, collaborator links.
- `assets/css/site.css` holds all styles. The design tokens are CSS variables at the top.
- `assets/img/projects/<slug>/NNN_<original-name>.webp` are the project images (~1500px
  wide WebP) plus `thumb.*` for the grid. `assets/img/site/` holds the logo, favicon, home
  hero, About images (headshot, gear, `clients/` logos) and Articles images. Keep these
  filenames: the page fragments refer to them.
- `.github/workflows/deploy.yml` runs build.py with `configure-pages`' `base_path`, then
  uploads `_site` with `upload-pages-artifact` and deploys with `deploy-pages`.
- `tools/import_squarespace.py` was the one-time copy from Squarespace. It reads
  `/<slug>?format=json`, downloads `?format=1500w` images as WebP, and writes the content
  files.

URLs match the old Squarespace site: `/projects/`, `/<slug>/` per project, `/about/`,
`/articles/`, `/contact/`. The projects page also has a small script that redirects old
`/projects#/<slug>/` links. Keep existing slugs stable, because people link to them.

## Design reference (taken from the live Squarespace CSS)

- Background `#1f242e`, text white, links and headings yellow `#ffd500`, accent cyan `#0ff`.
- Font: Source Sans 3 from Google Fonts. The original used Adobe Fonts' "Source Sans Pro".
  Body is weight 300, 16px/1.6.
- Content max width 1100px with 65px side padding (24px under 800px).
- Nav: 12px uppercase, 2px letter-spacing, yellow at 50% opacity; the active item is cyan.
  Right side: the 75px diamond logo with "ROUND ANGLE SCREEN CONTENT" (10px, 3px tracking,
  cyan) under it. A 1px yellow rule sits below the header. On the home page the logo is
  hidden.
- Project page: description left (5fr) and a vertical stack of images/embeds right (6fr),
  8px apart; "prev / next" right-aligned below; then the full project grid.
- Grid: 3 columns (2 on mobile), 5:4 cover thumbnails, cyan 12px titles centered below.
- h1 48px, h2 28.8px, both weight 300 with 1px tracking.

## Decisions already made (don't undo without asking)

- **Host: GitHub Pages**, deployed via GitHub Actions. Considered Cloudflare, Netlify and
  Vercel. The site is images plus code, so the free GitHub tier fits.
- **No framework or build dependencies.** Plain HTML/CSS and a stdlib Python script, so
  nothing needs upgrading.
- **Video is never hosted in the repo.** It's embedded from framerate.tv (preferred) or
  YouTube. All Vimeo embeds were removed on purpose (11 of them, on the Robin Hood
  2022/2023/2024 pages).
- **Articles stays built at `/articles/` but is not linked from anywhere.** It's not in
  `NAV`. Don't add links to it. It's still listed in `sitemap.xml`.
- **The domain stays registered where it is (GoDaddy).** Google Workspace email runs on
  the same domain. Any DNS change must leave the MX, SPF, DKIM and DMARC records alone.
- Fixes already applied during the copy: the "Naming for Legacy" read-more link, the
  `ttps://` link on Robin Hood 2022, the duplicate Turner logo on About, and alt text on
  images.

## Gotchas

- `tools/import_squarespace.py --force` overwrites `content/projects/*` with whatever is on
  Squarespace. That brings the Vimeo embeds back and erases any edits made here. Without
  `--force` it only fills in missing files and images. It also only works while the
  Squarespace site is live; after cancellation it's a historical record, not a tool.
- Repo size budget: GitHub Pages sites max out at 1 GB, and `assets/img` was ~374 MB after
  import. Add new project images as WebP around 1500px wide, not camera originals.
- Claude's remote file tools can't write inside `.github/` in Andrew's folder. If the
  workflow needs changing from a cloud/remote session, write the file elsewhere and ask
  Andrew to move it.
- Remote shells may not be allowed to delete files in the folder, and `build.py` clears
  `_site/` on each build. If a build fails with "Operation not permitted", build in a
  scratch copy to test, and let Andrew rebuild locally.
- If the live site shows the README in a Jekyll theme, the repo's Pages source has slipped
  back to "Deploy from a branch". GitHub's own "pages build and deployment" then races the
  "Deploy site" workflow and can overwrite it (happened 2026-12-11). Fix: Settings → Pages →
  Source: GitHub Actions (ignore the Jekyll/Static HTML starter templates), then redeploy.
- `width`/`height` on images come from Squarespace's original size scaled to 1500 wide.
  Only the aspect ratio matters; they're there to prevent layout shift.

## When adding a project

The usual route is `tools/add_project.py` (README "Adding a project"): Andrew drops photos,
movies, `thumb.*` and `Text.txt` in `_IMPORT/<Folder>/`; run it with `--dry-run` first and
show him the order. It uploads movies through the FrameRate API (https://api.framerate.tv/v1,
docs at framerate.tv/developers, sign-in needed), publishes them into a library folder named
after the import folder, and writes the page. The token lives in the macOS Keychain (service
`framerate-api`): never print it, echo it or write it to a file. The `Text.txt` → HTML step is a
draft: proofread it (em dashes, italic album/show titles, grammar) and ask before rewording.
`_IMPORT/_Complete/` holds finished imports. **Never import, convert or upload anything in
`_IMPORT/_Not_Yet/`** (Andrew's rule, 2026-12-11; the script refuses it too). He moves a
folder up into `_IMPORT/` when it's ready.

By hand:

1. Put WebP images in `assets/img/projects/<slug>/` and choose a `thumb` image.
2. Create `content/projects/<slug>.json` (follow an existing one) and `<slug>.html`
   (description: paragraphs, then the role and collaboration blocks). Use this exact
   heading style (Andrew's choice, 2026-12-10; all projects now match it):
   ```html
   <p></p>
   <p><em>role</em><br>Designer<br>Animator</p>
   <p></p>
   <p><em>collaboration</em><br><a target="_blank" href="https://…">NAME IN CAPS</a>—Role | Role<br>…</p>
   <p></p>
   ```
   A collaborator with no link goes in `<span class="credit">NAME</span>` so it is still
   yellow like the linked names.
3. Add the slug to `content/projects.json`. The newest projects go first.
4. `python3 build.py --serve`, check the page and grid, then commit.
