# Around the Year(s): notes for AI sessions

- Live at https://around-the-year.laraas.ch (one shared password). Server steps: `deploy/DEPLOY.md`
  (photo upload, app update). Agents can't reach the server: give the owner short single commands from there.
- Decisions and history: `private/ROADMAP.md` (gitignored, local only). Read it before changing the design.
- Never in git: anything in `data/` or `private/`, photos, the password, the house drawing (it lives only on
  the server, in `aroundtheyear-data/house/`). Before each commit: `git ls-files` must show none of these.
- Git: work on branch `main` (public on GitHub); the local branch `master` holds private early history: never push it.
  Push only tested code; test UI changes with generated placeholder pictures (`scripts/make-placeholders.py`),
  never with real photos.
- Design source of truth: `public/app.js` + `public/style.css` (the generators in `design/` only rebuilt the old drafts).
