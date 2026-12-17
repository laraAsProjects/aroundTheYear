# Around the Year on the server

Live since 17.12.2026.

Runs in the shared server setup (`~/server/`, see `/workspace/CLAUDE.md` "Server for public apps") as one more
service `aroundtheyear` plus one Caddy block, at **https://around-the-year.laraas.ch** (DNS A record set 17.12.2026).
Everything is done by `setup-aroundtheyear.sh`, safe to run again (backups first, stops with a message, never deletes).
It builds from GitHub, so the code must be pushed first.

## First time

1. On the server: `cd ~/server`
2. Then:
   `curl -fsSLO https://raw.githubusercontent.com/laraAsProjects/aroundTheYear/main/deploy/setup-aroundtheyear.sh && sh setup-aroundtheyear.sh`
   It asks for the shared password (hidden) and the name shown in "Please tell …" messages.
3. House drawing, from the laptop terminal (in the project folder), one command:
   `scp -i ~/.ssh/laraas_web data/house/house-pencil.svg ubuntu@200.234.72.224:server/aroundtheyear-data/house/`
   Check it on the page, then delete it on the laptop (the drawing lives only on the server).

## Photos (each time)

This is the way actually used (no tools needed on the laptop; the app's image on the server has ImageMagick):

1. Laptop: one folder per view on the Desktop, e.g. `~/Desktop/aroundTheYear-photos/Treppe/2026-11-17.jpg`
   (views: `Treppe`, `Balkon`, `Fenster`, `Bett`; a second photo of a day: add `-2` or `b`, e.g. `2026-11-17b.jpg`).
   The file name is the only date (photos sent via a messenger carry a wrong date inside).
2. Laptop terminal (not logged in to the server), upload to a temporary `raw` folder:
   `scp -i ~/.ssh/laraas_web -r ~/Desktop/aroundTheYear-photos ubuntu@200.234.72.224:server/aroundtheyear-data/raw`
   (if `raw` still exists from an earlier run, delete it first: step 5.)
3. Server: if the folder names differ (lower case, `bed`), rename them to exactly `Treppe`, `Balkon`, `Fenster`, `Bett`:
   `cd ~/server/aroundtheyear-data/raw && ls` (then `mv treppe Treppe; ...` as needed).
4. Server, prepare (shrink, strip all metadata incl. GPS) straight into the app's photo folder; existing photos are skipped:
   `cd ~/server && A="docker compose run --rm --no-deps -v $PWD/aroundtheyear-data:/w aroundtheyear"`
   then `$A sh scripts/prepare-photos.sh /w/raw /w/photos` → `DONE: … new` and `Checked: no metadata`.
5. Server, delete the raw originals (they still carry GPS; the originals stay on the laptop):
   `rm -rf ~/server/aroundtheyear-data/raw`
6. Nothing to restart: the page shows them at the next reload.

Alternative with ImageMagick on the laptop: `sh scripts/prepare-photos.sh <your-folder> <ready-folder>`, then
`rsync -av --ignore-existing -e "ssh -i ~/.ssh/laraas_web" <ready-folder>/ ubuntu@200.234.72.224:server/aroundtheyear-data/photos/`.

## Update the app

Server: `cd ~/server && sh setup-aroundtheyear.sh` (rebuilds from GitHub `main`; password, photos and settings stay).
After a change to the setup script itself, fetch it first:
`cd ~/server && curl -fsSLO https://raw.githubusercontent.com/laraAsProjects/aroundTheYear/main/deploy/setup-aroundtheyear.sh && sh setup-aroundtheyear.sh`

## Later

- **Update** after a code change: the same command as in step 2 of "First time".
- **New password or name:** `cd ~/server && sh setup-aroundtheyear.sh --new-password` (everyone has to log in again).
- **Data:** only on the server in `~/server/aroundtheyear-data/` (`config.json`, `photos/<view>/`, `house/`). The app mounts it read-only.
- **Views:** running the setup again (the update command) sets the views in `config.json`, after a backup: if
  `views` is missing → Treppe, Balkon, Fenster, Bett; if it is exactly Treppe, Balkon, Fenster → Bett is added at the
  end. Any other list stays as it is; password and the rest are never touched. Other views later: edit `views` there, then `cd ~/server && docker compose restart aroundtheyear`.
- **Photos uploaded before the views** (directly in `photos/`) show in the first view; to move them:
  `cd ~/server/aroundtheyear-data/photos && mkdir -p Treppe && mv -n 20*.jpg Treppe/` (`-n` never overwrites).
- **Server log** (messages with a reference code): `cd ~/server && docker compose logs --tail 50 aroundtheyear`
