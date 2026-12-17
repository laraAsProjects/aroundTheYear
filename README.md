# Around the Year(s)

A page with the same photo, taken from the same spot and angle, every time we're there, shown on one year as a circle.
Photos, the password and the house drawing stay in the gitignored `data/` folder and on the server.

- Decisions: kept privately (not in this repo)
- Design: finished 17.12.2026 (decisions kept privately, outside this repo); the drafts page was deleted. The look can be rebuilt with `python3 design/gen-photoview.py <dir> --new-canvas` (needs the drawing in `data/house/`).
- Address: https://around-the-year.laraas.ch (live since 17.12.2026; server steps in [`deploy/DEPLOY.md`](deploy/DEPLOY.md)).

## The app (first version, 17.12.2026)

The year as a circle, the house in the middle. Tap a month: all its days open around the small year ring
(white = no photo, light cream = has a photo, gold outline = open). Tap a tinted day: its photo grows out of
the day into a gold frame, with the date and year. Several photos on one day: swipe, or the arrows and dots.
In the year view each day with a photo has a gold dot on the outer edge. Tapping a dot opens its photo
directly when it is clear which one is meant (only one photo day within about a fingertip, 22 px; with a
mouse 10 px); if several are that close, their month opens instead. Close or back returns to the year.
Photos from different years all show on the same day of the one year.

**Views:** the photo is taken from a few spots each time (now Treppe, Balkon, Fenster, Bett). Each view has its own
circle; small pencil icons at the bottom (a staircase, a balcony, a window, a bed) switch between them. The open month
stays open when switching. The last view is remembered on the device, and a link like
`https://around-the-year.laraas.ch/#Fenster` opens that view. With only one view there are no icons.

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
| `deploy/` | server setup script and steps (live since 17.12.2026) |
| `data/` | **never committed:** `config.json`, `photos/<view>/`, `house/house-pencil.svg` |

## Photos: one folder per view, the file name is the date

- One folder per view: `photos/Treppe/`, `photos/Balkon/`, `photos/Fenster/`, `photos/Bett/`. The views and their order are set in
  `config.json` (`"views": ["Treppe", "Balkon", "Fenster", "Bett"]`); the folder name is the name. Folder names: letters
  (also ä ö ü), digits, `-` and `_`. Other folders are ignored (and logged); a view without a folder is an empty circle.
  Photos lying directly in `photos/` are shown in the first view (fallback, logged).
- To add a view: add the folder and its name in `"views"`, then restart the app. It gets the small frame icon and its
  name (icons are drawn for Treppe, Balkon, Fenster and Bett).

The date comes **only from the file name** (photos sent via WhatsApp carry a wrong date inside):

- `2025-11-17.jpg` = the photo of 17 November 2025
- a second photo of a day: add `-2` or `b` (`2026-11-17-2.jpg` or `2026-11-17b.jpg`), then `-3`/`c` …
  Also accepted: `-b`, `_b`, `_2`, upper case (`2026-11-17B.JPG`). One letter or a number 2–99, nothing longer.
  On the page: the photo without a suffix first, then 2/b, 3/c …
- other names are ignored (the server logs them once), e.g. `2026-11-17bb.jpg`, `2026-11-17-1.jpg`, `2026-11-172.jpg`;
  impossible dates like `2025-02-30` too.
- 29 February: the circle has 365 days; a slot for 29 February appears only once there is a photo for it.

## Prepare and upload photos (on the laptop)

Needs ImageMagick once: Mac `brew install imagemagick` (Linux: `sudo apt install imagemagick`).

1. Make one folder with a subfolder per view, e.g. `Fotos/Treppe/`, `Fotos/Balkon/`, `Fotos/Fenster/`, `Fotos/Bett/`, and put the
   photos in, named by date as above (`.jpg`, `.jpeg`, `.png` or `.heic`).
2. In the project folder: `sh scripts/prepare-photos.sh <your-folder> <ready-folder>`
   - Makes `<ready-folder>/<view>/YYYY-MM-DD.jpg` (same subfolders): max 2000 px, turned upright, all metadata
     removed (incl. GPS); at the end it checks that no metadata is left.
   - Files with a wrong name, files outside a view folder (e.g. a drawing lying next to them) and other file types
     are listed and skipped (rename or move them, run it again). Nothing is guessed.
   - Safe to run again: photos already in the ready folder are skipped. Your originals are never changed.
3. Upload the whole ready folder with its subfolders: the command is in [`deploy/DEPLOY.md`](deploy/DEPLOY.md)
   ("Photos"). Only new photos are copied, nothing on the server is overwritten. No restart needed.

## Run locally

```sh
cp config.example.json data/config.json        # then edit: password (min. 8), secret (min. 16), ownerName
python3 scripts/make-placeholders.py data/photos --view Treppe   # test pictures (needs Pillow), per view
python3 scripts/make-placeholders.py data/photos --view Fenster --leap
npm start                                       # http://localhost:3000
```

`DATA_DIR=/some/folder` uses another data folder (with `config.json`, `photos/<view>/`, `house/`), `PORT=…` another port.
Without `data/house/house-pencil.svg` the circle simply has no house.
