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
- **New project:** add images under `assets/img/projects/<slug>/`, create `<slug>.json`
  and `<slug>.html`, and add the slug to `content/projects.json`. Its URL is `/<slug>/`.
- **Reorder projects:** reorder `content/projects.json`.

Then `python3 build.py --serve` to check, commit, and push.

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
