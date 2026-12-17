# Around the Year(s)

A page with the same photo, taken from the same spot and angle, every time we're there, shown on one year as a circle.
Photos, the password and the house drawing stay in the gitignored `data/` folder and on the server.

- Decisions: kept privately (not in this repo)
- Design: finished 17.12.2026 (decisions kept privately, outside this repo); the drafts page was deleted. The look can be rebuilt with `python3 design/gen-photoview.py <dir> --new-canvas` (needs the drawing in `data/house/`).
- Address: https://around-the-year.laraas.ch (not live yet; server steps in [`deploy/DEPLOY.md`](deploy/DEPLOY.md)).

## The app (first version, 17.12.2026)

The year as a circle, the house in the middle. Tap a month: all its days open around the small year ring
(white = no photo, light cream = has a photo, gold outline = open). Tap a tinted day: its photo grows out of
the day into a gold frame, with the date and year. Several photos on one day: swipe, or the arrows and dots.
Photos from different years all show on the same day of the one year.

- **One shared password.** A device that entered it once stays logged in (signed cookie, renewed on every
  visit; a new password logs everyone out). Without it the server sends nothing but the login page: no photo
  list, no photos, no house drawing.
- **No dependencies:** plain Node.js (>= 18), vanilla JS + SVG, fonts in `public/fonts/` (Italianno and
  Cormorant Garamond, SIL Open Font License, served from the app itself).
- **Problems:** people see a plain message; anything unexpected says "Please tell <name> (code ABC123)",
  and the server log has the details under the same code.

| Path | What |
|---|---|
| `server.js` | the whole server: login, photo list, serving photos and the house drawing |
| `public/` | the page: `app.html` + `app.js` (circle and photo view), `login.html`, `style.css`, fonts |
| `scripts/prepare-photos.sh` | shrinks photos to max 2000 px and removes all metadata (GPS location!) |
| `scripts/make-placeholders.py` | generated test pictures (no real photos) |
| `deploy/` | server setup script and steps (draft, not run yet) |
| `data/` | **never committed:** `config.json`, `photos/`, `house/house-pencil.svg` |

## Photos: the file name is the date

The date comes **only from the file name** (photos sent via WhatsApp carry a wrong date inside):

- `2025-11-17.jpg` = the photo of 17 November 2025
- `2025-11-17-2.jpg`, `2025-11-17-3.jpg` … = more photos of the same day
- other names are ignored (the server logs them once); impossible dates like `2025-02-30` too.
- 29 February: the circle has 365 days; a slot for 29 February appears only once there is a photo for it.

## Prepare and upload photos (on the laptop)

Needs ImageMagick once: Mac `brew install imagemagick` (Linux: `sudo apt install imagemagick`).

1. Put the photos in one folder and name them by date as above (`.jpg`, `.jpeg`, `.png` or `.heic`).
2. In the project folder: `sh scripts/prepare-photos.sh <your-folder> <ready-folder>`
   - Makes `<ready-folder>/YYYY-MM-DD.jpg`: max 2000 px, turned upright, all metadata removed (incl. GPS);
     at the end it checks that no metadata is left.
   - Files with a wrong name are listed and skipped (rename them, run it again). Nothing is guessed.
   - Safe to run again: photos already in the ready folder are skipped. Your originals are never changed.
3. Upload: the command is in [`deploy/DEPLOY.md`](deploy/DEPLOY.md) ("Photos"). No restart needed.

## Run locally

```sh
cp config.example.json data/config.json        # then edit: password (min. 8), secret (min. 16), ownerName
python3 scripts/make-placeholders.py data/photos --broken   # test pictures (needs Pillow); or your prepared photos
npm start                                       # http://localhost:3000
```

`DATA_DIR=/some/folder` uses another data folder (with `config.json`, `photos/`, `house/`), `PORT=…` another port.
Without `data/house/house-pencil.svg` the circle simply has no house.
