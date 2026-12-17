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

1. Laptop: one subfolder per view (`Treppe/`, `Balkon/`, `Fenster/`, `Bett/`), photos named `YYYY-MM-DD.jpg`
   (a second photo of a day: add `-2` or `b`, e.g. `2026-11-17b.jpg`), then `sh scripts/prepare-photos.sh <your-folder> <ready-folder>` (see README).
2. Laptop, upload the whole ready folder with its view subfolders (only new photos; never overwrites one on the server):
   `rsync -av --ignore-existing -e "ssh -i ~/.ssh/laraas_web" <ready-folder>/ ubuntu@200.234.72.224:server/aroundtheyear-data/photos/`
3. Nothing to restart: the page shows them at the next reload.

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
