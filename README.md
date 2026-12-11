# roundangle.tv

The ROUND ANGLE portfolio, rebuilt from Squarespace as a plain static site for GitHub Pages.
No frameworks: HTML/CSS, one Python build script, Python 3.9+ and no extra packages.

See `CLAUDE.md` for design notes and past decisions, and `docs/MIGRATION.md` for what's
left before switching the domain over.

## Folder layout

```
content/
  pages/         home, about, articles, contact (HTML fragments you edit directly;
                 articles is built at /articles/ but intentionally not in the menu)
  projects.json  project order (drives the grid and prev/next)
  projects/      <slug>.json = media list, <slug>.html = description
assets/
  css/site.css   all styling
  img/           project images (projects/<slug>/) and page images (site/)
tools/
  add_project.py          new project from an _IMPORT/ folder (uploads movies to FrameRate)
  import_squarespace.py   one-time copy from the live Squarespace site
docs/MIGRATION.md         migration checklist
CLAUDE.md                 context for Claude Code sessions
build.py         writes the finished site to _site/ (not committed)
.github/workflows/deploy.yml   builds and publishes on every push to main
```


## First run

```sh
cd ~/Documents/Coding/Web/Portfolio
python3 tools/import_squarespace.py   # pulls project data + images (a few hundred MB)
python3 build.py --serve              # open http://localhost:8000
```

The importer is safe to re-run: it skips images already downloaded and won't
overwrite project files you've edited (pass `--force` to refresh them from Squarespace).
If you get an SSL certificate error, run `Install Certificates.command` from your
Python folder in /Applications, or `pip3 install certifi`.

## Everyday editing

- **Text on a page:** edit `content/pages/<page>.html`.
- **Project description:** edit `content/projects/<slug>.html`.
- **Project images/videos:** edit `content/projects/<slug>.json`. Each item is either
  `{"type": "image", "src": "assets/img/projects/<slug>/file.webp", "width": …, "height": …}`
  or `{"type": "video", "embed": "<iframe src URL>", "aspect": "16/9"}`.
- **New project:** use `tools/add_project.py` (below), or do it by hand: add images under
  `assets/img/projects/<slug>/`, create `<slug>.json` and `<slug>.html`, and add the slug to
  `content/projects.json`. Its URL is `/<slug>/`.
- **Reorder projects:** reorder `content/projects.json`.

Then `python3 build.py --serve` to check, commit, and push.

## Adding a project

Put everything for the project in one folder under `_IMPORT/` (ignored by git). Folders
still in `_IMPORT/_Not_Yet/` are never imported; move one up into `_IMPORT/` when it's ready.

```
_IMPORT/My-Project-2027/
  MyProject__0001.jpg      photos (jpg, png, tif, webp), any size
  MyProject__0002.mov      movies (mov, mp4, m4v): uploaded to FrameRate
  MyProject__0003.jpg
  thumb.png                optional grid thumbnail (otherwise the first photo)
  Text.txt                 see below
```

Photos and movies appear in the order of the part after `__`. `Text.txt` is plain text:

```
CLIENT--Project Name 2027

First paragraph (also used as the Google/link-preview text).
Second paragraph.

role
Designer
Animator

collaboration
Company--Person--Role, Role
https://their-site.com
Person Without A Link--Role
```

Then:

```sh
python3 tools/add_project.py _IMPORT/My-Project-2027 --dry-run   # check the order
python3 tools/add_project.py _IMPORT/My-Project-2027             # do it
python3 build.py --serve                                         # proofread, then commit and push
```

The script uploads the movies to a FrameRate library folder named after the import folder,
publishes them, waits for processing, converts the photos to 1500px WebP, writes
`content/projects/<slug>.json` and a first draft of `<slug>.html`, and puts the project
first on the grid. Re-running needs `--replace`; movies already in your FrameRate library
(same title) are reused, not uploaded twice. Other options: `--framerate-prefix NAME` adds
videos already on FrameRate whose title starts with NAME, `--visibility owner_only` makes
uploads embed-only (paid plan), `--slug` and `--title` override the defaults. See `--help`.

**FrameRate token (one time).** Create a personal access token at
framerate.tv/account/developer with only the `videos.read` and `videos.write` scopes, then
store it in the macOS Keychain (paste it at the prompt, so it stays out of shell history):

```sh
security add-generic-password -a "$USER" -s framerate-api -w
```

Never put the token in the repo. To replace it, add `-U` to the same command; to revoke it,
use the developer page. A `FRAMERATE_TOKEN` environment variable also works.

## Publishing on GitHub Pages

1. Create an empty GitHub repo, then:
   ```sh
   git init -b main && git add . && git commit -m "Initial site"
   git remote add origin git@github.com:<you>/<repo>.git && git push -u origin main
   ```
2. Repo **Settings → Pages → Source: GitHub Actions**. Every push to `main` now builds and
   publishes the site (watch the **Actions** tab). It first appears at
   `https://<you>.github.io/<repo>/`.
3. A public repo is required on the free GitHub plan.

## Moving www.roundangle.tv over (when ready)

Keep Squarespace running until the GitHub version looks right, then:

1. GitHub **Settings → Pages → Custom domain:** `www.roundangle.tv`, then tick **Enforce HTTPS**
   once the certificate is issued. Also verify the domain under your GitHub *account*
   settings → Pages, so no one else can claim it.
2. At GoDaddy DNS, replace the Squarespace records:
   - `www` → CNAME → `<you>.github.io`
   - `@` (apex) → A records `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   (check GitHub's "Managing a custom domain" docs for the current values)
3. Leave the Google Workspace records (MX, SPF/TXT, DKIM, DMARC) alone; only the website
   records change, so email keeps working.

Old Squarespace links keep working: project pages stay at `/<slug>/`, and
`/projects#/<slug>/` links redirect to the project page.
