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

## Publish (about 5 minutes, done by Chen)

GitHub Pages on a *private* repository needs a paid plan, so the site goes into a small **public** repository that contains only this folder.

1. Create the public repository and push the folder (from the project root):

```bash
gh repo create yelp-restaurant-survival-site --public --description "Why restaurants fail: a data story (university project)"
```

```bash
rm -rf /tmp/site-publish && cp -R site /tmp/site-publish && cd /tmp/site-publish && git init -b main && git add . && git commit -m "Publish the data story" && git remote add origin https://github.com/ccchme/yelp-restaurant-survival-site.git && git push -u origin main
```

2. On github.com open the new repository → **Settings → Pages** → *Source*: **Deploy from a branch** → *Branch*: **main**, folder **/ (root)** → **Save**.
3. Wait about a minute. The site is at **https://ccchme.github.io/yelp-restaurant-survival-site/** (this is the address inside the QR code `figures/chen/11_qr_website.png`; if the account or repository name is different, the QR code must be made again).
4. Send the address to Ayham for the main `README.md` and the final deck.

To update the published site later: run `python site/build.py`, then repeat the second command of step 1 with `git push -f` in place of `git push -u` (the public repository holds only generated files, so overwriting it is fine).
