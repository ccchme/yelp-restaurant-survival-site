# Data-story website

A one-page scrolling story of the project: problem → who fails → what a star is worth → what customers say → prediction → explore → method.

| File | What it is |
|---|---|
| `build.py` | builds the page from the team's aggregated outputs |
| `index.html` | the page (generated: do not edit by hand, edit `build.py`) |
| `style.css` | the look |
| `maps/` | copies of the 3D map and the animated map from `figures/chen/` (generated) |

## Rebuild

```bash
python site/build.py
```

Run it again whenever something new lands on `main`. It fills in by itself:
- **Chapter 1** from `outputs/chen/` (numbers and charts).
- **Chapter 2** from `outputs/nikola/`.
- **Chapters 3 and 4** from the "Dashboard tiles" and slide titles in `slides/davoud.md` and `slides/ayham.md`. Until those files are on `main` the chapters show a "being written" note.
- **The Tableau dashboard** is embedded as soon as the link is in `tableau/README.md` ("**Published link:** https://public.tableau.com/…").

To look at it locally:

```bash
python -m http.server 8765 --directory site
```

then open http://localhost:8765.

## What must never go in here

The website is public and the Yelp data may not be redistributed. `site/` contains **aggregated results only**: percentages, counts per group, counts per 1 km hexagon. No restaurant-level file (for example `outputs/chen/tableau_restaurants.csv`) may be copied here. `build.py` only reads the small result tables.

## Published

**Live at https://ccchme.github.io/yelp-restaurant-survival-site/** (since 2026-12-02; this is the address inside the QR code `figures/chen/11_qr_website.png`).

GitHub Pages on a *private* repository needs a paid plan, so the site lives in a small **public** repository that contains only a copy of this folder: https://github.com/ccchme/yelp-restaurant-survival-site (Pages: branch `main`, folder `/`).

To update the published site after a rebuild (from the project root):

```bash
python site/build.py
```

```bash
rm -rf /tmp/site-publish && git clone -q https://github.com/ccchme/yelp-restaurant-survival-site.git /tmp/site-publish && cp -R site/. /tmp/site-publish/ && cd /tmp/site-publish && git add . && git commit -m "Update the data story" && git push
```

The new version is online about a minute later.
