# Squarespace → GitHub Pages migration

Status log for moving www.roundangle.tv off Squarespace. Update it as steps are done.

## Done (2026-12-10)

- [x] Chose GitHub Pages (static site, images in the repo, video embedded from framerate.tv)
- [x] Rebuilt the layout as a static site (`build.py`, `content/`, `assets/`)
- [x] Imported all 17 projects and images from Squarespace (~374 MB of WebP)
- [x] Removed all Vimeo embeds (Robin Hood 2022, 2023, 2024)
- [x] Hid Articles from the nav (page still exists at `/articles/`)
- [x] Moved the deploy workflow into `.github/workflows/deploy.yml`

## Still to do

- [ ] `git init`, create the GitHub repo (public on the free plan), push `main`
- [ ] Repo Settings → Pages → Source: **GitHub Actions**; confirm the first deploy in the Actions tab
- [ ] Review the GitHub-hosted version against the live site, page by page
- [ ] Confirm where roundangle.tv's DNS is managed (believed to be GoDaddy)
- [ ] Verify the domain in GitHub account settings → Pages (prevents domain takeover)
- [ ] Add custom domain `www.roundangle.tv` in repo Pages settings
- [ ] DNS: `www` CNAME → `<user>.github.io`; apex A records → GitHub Pages IPs (check
      GitHub's current docs); leave the Google Workspace MX/SPF/DKIM/DMARC records untouched
- [ ] Enforce HTTPS once GitHub issues the certificate
- [ ] Check that email still sends and receives after the DNS change
- [ ] Cancel Squarespace, but first confirm the domain isn't registered *through* Squarespace

## Content follow-ups (optional)

- Robin Hood 2022/2023/2024 lost their Vimeo videos; re-add them as framerate.tv embeds if wanted
- YouTube embeds remain on Super Bowl LI (1) and Super Bowl LIII (2)
- Robin Hood 2022 credits: the link reads `DAPPER PRODUCTION` with the `S` outside the link
- Smashing Pumpkins description has a doubled apostrophe: "creator'’ content"
- About → Gear: "packing lite" (likely "packing light")
