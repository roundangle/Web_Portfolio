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

- [x] Pushed to GitHub: public repo `roundangle/Web_Portfolio`
- [x] Repo Settings → Pages → Source: **GitHub Actions** (it was briefly on "Deploy from a branch", which added a harmless `CNAME` file to the repo)
- [ ] Review the live site page by page (spot-checked 2026-12-10: all pages, images, embeds OK)
- [x] DNS is managed at GoDaddy (nameservers ns53/ns54.domaincontrol.com)
- [ ] Verify the domain in GitHub account settings → Pages (prevents domain takeover)
- [x] Custom domain `www.roundangle.tv` set in repo Pages settings
- [x] DNS switched 2026-12-10: `www` CNAME → `roundangle.github.io`, apex A → 185.199.108–111.153;
      Google Workspace MX/SPF untouched (no DKIM/DMARC records exist yet). Pre-switch backup kept outside the repo.
- [x] HTTPS enforced; roundangle.tv redirects to https://www.roundangle.tv
- [ ] Check that email still sends and receives after the DNS change
- [ ] Cancel Squarespace after a few days on GitHub (domain is at GoDaddy, not Squarespace)
- [ ] After cancelling, delete the Squarespace verification CNAME `ozh9if2lppni9coehfl4` at GoDaddy
- [ ] Optional: add DKIM and DMARC for Google Workspace email

## Content follow-ups (optional)

- Robin Hood 2022/2023/2024 lost their Vimeo videos. On 2026-12-11 `rhbb22 0001` (2022, 2nd item)
  and `rhbb23 web 0024` (2023, after photo Web_0023) were added from FrameRate. Still empty, waiting
  on FrameRate uploads: 4 spots on 2022 (original slots 6, 13–15), 3 on 2023 (near photos 0014,
  0017, 0042–0044), 2 on 2024 (near photos 0054/0055 and 0062). Gaps in the `NNN_` image prefixes
  show where each one sat.
- YouTube embeds remain on Super Bowl LI (1) and Super Bowl LIII (2)
- Robin Hood 2022 credits: the link reads `DAPPER PRODUCTION` with the `S` outside the link
- Smashing Pumpkins description has a doubled apostrophe: "creator'’ content"
- About → Gear: "packing lite" (likely "packing light")
