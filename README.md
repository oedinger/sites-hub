# sites-hub

Personal Hub — https://sites.oedinger.stream/

## Layout

- `site/index.html` — the live hub (current design)
- `deploy.py` — deploy a static dir to the Cloudflare Pages project `sites-hub`
- `preview/` — the Personal Hub redesign (spec v1.0, 30.11.2026), branch `design/personal-hub-v1`
  - `preview/build.py` — builds `preview/index.html` from the catalog + local Lucide SVGs
  - `preview/index.html` — the redesigned hub (built, static, no framework)
  - `preview/manifest.webmanifest`, `preview/icon-*.png` — PWA
  - `deploy-preview.py` — deploys `preview/` to the Pages project `sites-hub-preview`
- Preview live at https://sites-hub-preview.pages.dev/ (not production)

## Deploy

```sh
python3 deploy.py site            # production (sites-hub)
python3 deploy-preview.py preview # preview (sites-hub-preview)
```

Both scripts need the `custom.cloudflare` credential (VM authd surrogate) or an
equivalent Cloudflare token. Git pushes run from the Pi over SSH (pi-backup key).
